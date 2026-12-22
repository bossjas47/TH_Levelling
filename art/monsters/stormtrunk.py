"""งวงพายุ (บอสเกต A) - นกพายุยักษ์หัวช้าง ออกแบบเองโดยหยิบแรงบันดาลใจจากตำนานพื้นบ้านเรื่องนกหัสดีลิงค์
ขนหินชนวนปลายทอง หูเป็นพัดขนนก งาแตกกิ่งสองคู่ บ่าม้วนเป็นก้อนเมฆ ใต้ปีกมีเส้นสายฟ้าม่วง (กางปีกเมื่อไร = เตือนภัย)"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

NAME = "stormtrunk"
F = np.float32
# 0 หนังหินชนวน 1 เงาเข้ม 2 เล็บ/แข้ง 3 โคนงา 4 ปลายงา 5 ขนเข้ม 6 ขนอ่อน 7 ใต้ปีก 20 แผ่นเกราะมัน 21 ทองเย็น 24 สายฟ้าม่วง
PAL = {0: "#43476a", 1: "#25243f", 2: "#4d4867", 3: "#6d6684", 4: "#c9c6dc", 5: "#373d68", 6: "#565e92", 7: "#332a60", 20: "#363a62", 21: "#b8a670", 24: "#a98bff"}

TRP = [(0, -2.02, 3.86), (0, -2.38, 3.54), (0, -2.60, 3.12), (0, -2.69, 2.66), (0, -2.68, 2.20), (0, -2.63, 1.76), (0, -2.66, 1.33), (0, -2.88, 0.98), (0, -3.24, 0.84)]
TRUNK = [f"trunk{i_ + 1}" for i_ in range(8)]
TRR = (0.36, 0.32, 0.28, 0.25, 0.22, 0.20, 0.19, 0.19)                                       # ระยะห่างพื้นของแต่ละข้องวง
BONES = {
    "root": (None, (0, 0, 0), (0, 0.4, 0)),
    "hips": ("root", (0, 0.55, 2.30), (0, 0.12, 2.48)),
    "spine": ("hips", (0, 0.12, 2.48), (0, -0.28, 2.72)),
    "chest": ("spine", (0, -0.28, 2.72), (0, -0.72, 3.06)),
    "neck1": ("chest", (0, -0.72, 3.10), (0, -0.98, 3.48)),
    "neck2": ("neck1", (0, -0.98, 3.48), (0, -1.22, 3.82)),
    "head": ("neck2", (0, -1.22, 3.82), (0, -1.95, 3.95)),
    "jaw": ("head", (0, -1.44, 3.56), (0, -1.98, 3.20)),
    "tail1": ("hips", (0, 1.00, 2.36), (0, 1.52, 2.31)),
    "tail2": ("tail1", (0, 1.52, 2.31), (0, 2.60, 2.12)),
    "crest1": ("head", (0, -1.12, 4.66), (0, -0.70, 5.02)),
    "crest2": ("crest1", (0, -0.70, 5.02), (0, -0.10, 5.20)),
}
for i_, n_ in enumerate(TRUNK):
    BONES[n_] = ("head" if i_ == 0 else TRUNK[i_ - 1], TRP[i_], TRP[i_ + 1])
SH, EL, WR, HA = (0.62, -0.22, 3.22), (1.52, 0.12, 3.84), (2.82, 0.04, 4.16), (3.60, 0.06, 4.02)
for s_, x_ in ((".L", 1), (".R", -1)):
    q_ = lambda p, x_=x_: (p[0] * x_, p[1], p[2])
    BONES["leg1" + s_] = ("hips", q_((0.46, 0.28, 2.10)), q_((0.60, -0.18, 1.50)))
    BONES["leg2" + s_] = ("leg1" + s_, q_((0.60, -0.18, 1.50)), q_((0.62, 0.50, 0.98)))
    BONES["leg3" + s_] = ("leg2" + s_, q_((0.62, 0.50, 0.98)), q_((0.62, 0.02, 0.0)))
    BONES["toeF" + s_] = ("leg3" + s_, q_((0.62, 0.02, 0.18)), q_((0.62, -0.60, 0.05)))
    BONES["toeB" + s_] = ("leg3" + s_, q_((0.62, 0.16, 0.16)), q_((0.62, 0.56, 0.05)))
    BONES["ear1" + s_] = ("head", q_((0.44, -1.30, 4.12)), q_((0.92, -1.12, 4.14)))
    BONES["ear2" + s_] = ("ear1" + s_, q_((0.92, -1.12, 4.14)), q_((1.50, -0.92, 4.06)))
    BONES["wing1" + s_] = ("chest", q_(SH), q_(EL))
    BONES["wing2" + s_] = ("wing1" + s_, q_(EL), q_(WR))
    BONES["wing3" + s_] = ("wing2" + s_, q_(WR), q_(HA))
    BONES["wing4" + s_] = ("wing3" + s_, q_(WR), q_((3.70, 0.06, 3.70)))                    # พัดขนปีกนอก
    BONES["wingS" + s_] = ("wing2" + s_, q_(EL), q_((1.90, 0.12, 3.10)))                    # พัดขนปีกใน
    BONES["tailf" + s_] = ("tail1", q_((0.10, 1.46, 2.31)), q_((0.70, 2.40, 2.14)))
H = {n: np.array(b[1], F) for n, b in BONES.items()}
T = {n: np.array(b[2], F) for n, b in BONES.items()}


# ---------------------------------------------------------------- ตัวช่วยเฉพาะไฟล์นี้
def tidy(ch):
    used = sorted({i for f in ch.f for i in f})
    mp = {o: k for k, o in enumerate(used)}
    ch.f = [tuple(mp[i] for i in f) for f in ch.f]
    ch.v, ch.c = ch.v[used], ch.c[used]
    if ch.w:
        ch.w = {b: a[used] for b, a in ch.w.items()}
    return ch


def bind(N, t, bones):
    """bones = ชื่อ | {ชื่อ: น้ำหนัก} | รายการไล่ตามยาว"""
    if isinstance(bones, str):
        bones = {bones: 1.0}
    if isinstance(bones, dict):
        return {b: np.full(N, a, F) for b, a in bones.items()}
    return S._chain_weights(t, bones)


def plume(pts, w, nrm, bones, n=5, th=0.10, main=5, tip=21, under=7, prof=(0.42, 0.85, 1.0, 0.86, 0.0), tipseg=1, c0=0.5, vein=0.0, off=0.10, t0=0.0, t1=1.0):
    """ขนนกใหญ่: หน้าตัดว่าว ด้าน nrm สีหลัก อีกด้านสี under ปลายสีทอง และเส้นเรืองตามก้าน (vein = ความกว้าง) ที่ด้านใต้"""
    P = S.catmull(pts, n)
    Tn = S.norm(np.gradient(P, axis=0))
    t = np.linspace(0, 1, n)
    q = np.interp(t, np.linspace(0, 1, len(prof)), prof)
    V, C, G = [], [], []
    for i in range(n):
        s = S.norm(np.cross(S.v3(nrm), Tn[i]))
        u = np.cross(Tn[i], s)
        h = w * q[i] * 0.5
        d = th * w * (0.35 + 0.65 * q[i]) * 0.5 if q[i] > 0 else 0
        o = s * (off * w * q[i])
        V += [P[i] - s * h, P[i] + o + u * d, P[i] + s * h, P[i] + o - u * d]
        C += [(c0 + (1 - c0) * t[i],) * 3] * 4
        G.append((P[i] + o - u * (d + 0.004 + 0.02 * w), s))
    faces, fs = [], []
    for r in range(n - 1):
        gold = r >= n - 1 - tipseg
        for i in range(4):
            j = (i + 1) % 4
            faces.append((r * 4 + j, r * 4 + i, (r + 1) * 4) if q[r + 1] <= 0 else (r * 4 + j, r * 4 + i, (r + 1) * 4 + i, (r + 1) * 4 + j))
            fs.append(tip if gold else (main if i < 2 else under))
    tt = list(np.repeat(t, 4))
    if vein > 0:
        b = len(V)
        m = n - 1
        for i in range(m):
            k = vein * 0.5 * (1 - 0.85 * i / (m - 1))
            V += [G[i][0] - G[i][1] * k, G[i][0] + G[i][1] * k]
            C += [(1, 1, 1)] * 2
            tt += [t[i]] * 2
        for i in range(m - 1):
            faces.append((b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2))
            fs.append(24)
    V = np.asarray(V, F)
    return tidy(S.Chunk(V, faces, main, None, 28, color=np.asarray(C, F), weights=bind(len(V), t0 + (t1 - t0) * np.asarray(tt, F), bones), fslot=fs))


def onto(sc, p, it=4):
    p = np.atleast_2d(np.asarray(p, F))
    for _ in range(it):
        p = p - sc.grad(p) * sc.dist(p)[:, None]
    return p


def fscale(sc, p, flow, L, w, slot=6, tip=21, lift=0.045, shade=1.0, bones=None):
    """ขนแผ่นแนบลำตัว ปลายทองเผยอ (6 สามเหลี่ยม)"""
    c = onto(sc, p)
    n = sc.grad(c)[0]
    c = c[0]
    f = S.norm(S.v3(flow) - n * float(S.v3(flow) @ n))
    s = np.cross(n, f)
    P = np.stack([c - f * L * 0.45, c + s * w * 0.5, c - s * w * 0.5, c + s * w * 0.31 + f * L * 0.33, c - s * w * 0.31 + f * L * 0.33, c + f * L * 0.58])
    P = onto(sc, P, 3)
    N = sc.grad(P)
    P = P + N * np.array([[-0.01], [0.18], [0.18], [0.72], [0.72], [1.0]], F) * lift
    V = np.concatenate([P, (c + n * lift * 0.95 + f * L * 0.04)[None]]).astype(F)
    fc = [(0, 1, 6), (0, 6, 2), (1, 3, 6), (6, 4, 2), (6, 3, 4), (4, 3, 5)]
    if float(np.cross(V[1] - V[0], V[6] - V[0]) @ n) < 0:
        fc = [tuple(reversed(q)) for q in fc]
    k = np.array([0.35, 0.62, 0.62, 0.95, 0.95, 1.0, 0.85], F)[:, None] * shade
    return S.Chunk(V, fc, slot, None, 20, color=np.repeat(k, 3, 1).astype(F), weights=bind(7, None, bones) if bones else sc.weights(V), fslot=[slot] * 5 + [tip])


def inlay(sc, pts, w, slot=21, n=8, lift=0.010, taper=(1, 1), zig=0.0, axis=1):
    """เส้นฝังบนผิวก้อนปั้น (2 สามเหลี่ยมต่อช่วง)  zig = หักไปมาเหมือนสายฟ้า"""
    P = S.catmull(pts, n)
    P[1:-1, axis] += zig * np.where(np.arange(1, n - 1) % 2, 1, -1)
    P = onto(sc, P)
    N = sc.grad(P)
    B = S.norm(np.cross(S.norm(np.gradient(P, axis=0)), N))
    k = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper)[:, None] * w * 0.5
    V = np.concatenate([q - sc.grad(q) * (sc.dist(q)[:, None] - lift) for q in (P - B * k, P + B * k)]).astype(F)
    faces = []
    for i in range(n - 1):
        f = (i, i + 1, n + i + 1, n + i)
        faces.append(f if float(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ N[i]) > 0 else tuple(reversed(f)))
    return S.Chunk(V, faces, slot, np.concatenate([N, N]).astype(F), weights=sc.weights(V))


def tusk(pts, r0, r1, n=9, seg=7, slots=(3, 3, 4, 4), belly=0.35):
    """งา: โค้งลื่น หน้าตัดเหลี่ยมมน ปลายแหลม สีไล่โคนเข้มไปปลายซีด"""
    P = S.catmull(pts, n)
    Tn = S.norm(np.gradient(P, axis=0))
    x = S.norm(np.cross((0, 0, 1.0), Tn[0]))
    V, C, faces, fs = [], [], [], []
    for i in range(n):
        x = S.norm(x - Tn[i] * float(x @ Tn[i]))
        y = np.cross(Tn[i], x)
        t = i / (n - 1)
        r = r0 + (r1 - r0) * t ** 1.15 + r0 * belly * 0.25 * math.sin(math.pi * min(1, t * 1.6)) * (1 - t)
        for k in range(seg):
            a = 2 * math.pi * k / seg
            V.append(P[i] + (x * math.cos(a) + y * math.sin(a)) * r)
            C.append((0.55 + 0.45 * t,) * 3)
    for r in range(n - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((r * seg + k, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + k))
            fs.append(slots[min(len(slots) - 1, int((r + 0.5) / (n - 1) * len(slots)))])
    V.append(P[-1] + Tn[-1] * r1 * 3.2)
    C.append((1, 1, 1))
    for k in range(seg):
        faces.append(((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, n * seg))
        fs.append(slots[-1])
    return S.Chunk(np.asarray(V, F), faces, slots[0], None, 40, color=np.asarray(C, F), fslot=fs)


def sweep(pts, ra, rb, nrm, slot, seg=6, n=16, bones="chest", angle=40, shade=None, cap=(True, True)):
    """ลากหน้าตัดวงรีตามเส้นโค้ง  ra = รัศมีในระนาบ  rb = รัศมีตามแนว nrm (รายการไล่)"""
    P = S.catmull(pts, n)
    Tn = S.norm(np.gradient(P, axis=0))
    t = np.linspace(0, 1, n)
    ip = lambda r: np.interp(t, np.linspace(0, 1, len(r)), r)
    A_, B_ = ip(ra), ip(rb)
    ch = S.loft([dict(c=P[i], r=(A_[i], B_[i]), dir=Tn[i], up=nrm) for i in range(n)], slot, seg, angle=angle, cap=cap)
    ch.w = bind(len(ch.v), np.repeat(t, seg), bones)
    if shade:
        ch.c = ch.c * np.repeat(ip(shade), seg)[:, None].astype(F)
    return ch


def spiral(c, u, v, nrm, R0, R1, a0, turn, n, rise=0.0):
    """จุดบนก้นหอยเมฆ"""
    k = np.linspace(0, 1, n)
    a = np.radians(a0 + turn * k)
    r = R0 * (R1 / R0) ** k
    return S.v3(c) + (np.cos(a) * r)[:, None] * S.norm(u) + (np.sin(a) * r)[:, None] * S.norm(v) + (rise * k)[:, None] * S.norm(nrm)


def fan(a):
    a = math.radians(a)
    return np.array([math.cos(a), 0, math.sin(a)], F)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.6, ao_scale=2.6)
    add = m.add
    mir = dict(mir=True)

    # ---------------- ลำตัว: อกนกล่าเหยื่อลึก ไหล่หนา เอวเรียวไปโคนหาง ต้นขาขนฟู
    b = S.Sculpt(5, voxel=0.050, adapt=0.35, wsoft=0.10)
    b.add(S.ell((0, 0.24, 2.46), (0.62, 0.94, 0.64), (-30, 0, 0)), 0.2, "spine")
    b.add(S.ell((0, -0.44, 2.92), (0.74, 0.70, 0.80), (-24, 0, 0)), 0.22, "chest")
    b.add(S.ell((0, -0.80, 2.70), (0.46, 0.40, 0.60), (-12, 0, 0)), 0.16, "chest")
    b.add(S.ell((0, 0.66, 2.34), (0.50, 0.62, 0.46), (-10, 0, 0)), 0.2, "hips")
    b.add(S.cone((0, 0.98, 2.36), (0, 1.52, 2.31), 0.34, 0.19), 0.16, "tail1")
    b.add(S.ell((0.60, -0.26, 3.12), (0.36, 0.44, 0.44), (0, 20, 0)), 0.14, "chest", **mir)
    b.add(S.cone((0, -0.62, 3.06), (0, -0.98, 3.50), 0.60, 0.50), 0.18, "neck1")
    b.add(S.cone((0, -0.98, 3.50), (0, -1.26, 3.86), 0.50, 0.44), 0.12, "neck2")
    l1, l2, l3 = H["leg1.L"], H["leg2.L"], H["leg3.L"]
    b.add(S.cone(l1 + (0.03, -0.02, 0), l2 + (0, 0.05, 0.05), 0.44, 0.29), 0.14, "leg1.L", **mir)
    b.add(S.cone(l2 + (0, 0.04, 0.02), l2 * 0.45 + l3 * 0.55, 0.28, 0.14), 0.10, "leg2.L", **mir)
    m.sculpt(b, tris=1650)

    # ---------------- แข้งและกรงเล็บ
    g = S.Sculpt(2, voxel=0.030, adapt=0.35, wsoft=0.05)
    g.add(S.cone(l2 * 0.5 + l3 * 0.5, l3, 0.13, 0.125), 0.03, "leg2.L", **mir)
    g.add(S.cone(l3, (0.62, 0.13, 0.24), 0.120, 0.095), 0.03, "leg3.L", **mir)
    g.add(S.ell((0.62, 0.07, 0.16), (0.15, 0.17, 0.12)), 0.05, "leg3.L", **mir)
    toes = []
    for a, L in ((0, 0.62), (30, 0.55), (-30, 0.55)):
        d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a)), 0])
        p = np.array([0.62, 0.02, 0.0]) + d * 0.06
        g.tube([p + (0, 0, 0.17), p + d * L * 0.40 + (0, 0, 0.23), p + d * L * 0.78 + (0, 0, 0.13)], [0.100, 0.088, 0.066], "toeF.L", k=0.03, n=5, **mir)
        toes.append((p + d * L * 0.72, d, "toeF.L", 1.0))
    g.tube([(0.62, 0.14, 0.17), (0.62, 0.33, 0.21), (0.62, 0.48, 0.12)], [0.095, 0.080, 0.062], "toeB.L", k=0.03, n=4, **mir)
    toes.append((np.array([0.62, 0.45, 0.0]), np.array([0, 1.0, 0]), "toeB.L", 0.9))
    m.sculpt(g, tris=860)
    for p, d, bn, k in toes:
        q = [p + (0, 0, 0.13), p + d * 0.13 * k + (0, 0, 0.185), p + d * 0.27 * k + (0, 0, 0.115), p + d * 0.335 * k + (0, 0, 0.005)]
        c = tusk(q, 0.068 * k, 0.012, n=5, seg=5, slots=(1, 4), belly=0)
        add(c, bone=bn, **mir)
    for i in range(5):                                                                         # แผ่นหน้าแข้ง
        k = i / 4
        add(fscale(g, l3 * (1 - k) + S.v3((0.62, 0.10, 0.28)) * k + (0, -0.15, -0.02), (0, -0.3, -1), 0.26, 0.20, slot=6, lift=0.030, bones="leg3.L"), **mir)
    for i, (a, L) in enumerate(((-150, 0.60), (-120, 0.72), (-85, 0.78), (-50, 0.76), (-15, 0.68), (20, 0.58))):      # ขนขาฟู
        d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a)), 0])
        o = l2 * 0.72 + l3 * 0.28 + d * np.array([0.20, 0.26, 0]) + (0, 0, 0.20)
        add(plume([o, o + d * 0.07 + (0, 0.03, -L * 0.5), o + d * 0.02 + (0, 0.08, -L)], 0.30, d + (0, 0, 0.2), "leg2.L" if i % 2 else {"leg1.L": 0.4, "leg2.L": 0.6}, n=4, main=5, tip=6, prof=(0.6, 1.0, 0.8, 0)), **mir)

    for r in range(4):                                                                         # ขนแผ่นต้นขา
        for i in range(4):
            a = math.radians(-14 + 34 * i + 17 * (r % 2))
            k = 0.10 + 0.27 * r
            o = l1 * (1 - k) + l2 * k + np.array([math.sin(a) * 0.5, -math.cos(a) * 0.5, 0.02])
            add(fscale(b, o, (0.03, 0.12, -1), 0.38, 0.30, slot=5, tip=6 if (i + r) % 3 else 21, lift=0.050, shade=1.05 - 0.06 * r), **mir)

    # ---------------- หัวช้าง: หน้าผากโหนกสองลอน คิ้วเฉียงดุ โคนงาหนา
    he = S.Sculpt(0, voxel=0.034, adapt=0.30, wsoft=0.07)
    he.add(S.ell((0, -1.40, 4.18), (0.56, 0.60, 0.58)), 0.10, "head")
    he.add(S.ell((0.21, -1.42, 4.52), (0.32, 0.42, 0.32), (12, 0, 0)), 0.08, "head", **mir)
    he.add(S.cone((0, -1.62, 4.24), (0, -2.02, 3.86), 0.46, 0.36), 0.12, "head")
    he.add(S.cone((0, -1.98, 3.90), (0, -2.36, 3.56), 0.350, 0.315), 0.08, "trunk1")
    he.add(S.ell((0.36, -1.60, 3.96), (0.26, 0.40, 0.36)), 0.10, "head", **mir)
    he.add(S.cone((0.27, -1.74, 3.80), (0.41, -2.04, 3.54), 0.215, 0.185), 0.07, "head", **mir)      # เบ้างาใหญ่
    he.add(S.cone((0.40, -1.58, 3.78), (0.62, -1.78, 3.60), 0.170, 0.125), 0.06, "head", **mir)      # เบ้างาเล็ก
    he.add(S.cone((0.17, -2.03, 4.13), (0.56, -1.66, 4.36), 0.085, 0.060), 0.045, "head", **mir)     # สันคิ้ว
    he.cut(S.ell((0.455, -1.870, 4.085), (0.150, 0.100, 0.070), (0, -16, 40)), 0.03, **mir)
    m.sculpt(he, tris=1250)
    j = S.Sculpt(0, voxel=0.034, adapt=0.35, wsoft=0.05)
    j.add(S.cone((0, -1.46, 3.54), (0, -1.96, 3.16), 0.215, 0.100), 0.05, "jaw")
    j.add(S.cone((0.12, -1.42, 3.58), (0.06, -1.84, 3.28), 0.13, 0.09), 0.05, "jaw", **mir)
    m.sculpt(j, tris=170, field=False)
    tongue = S.slab([(-0.10, 0.0), (0.10, 0.0), (0.175, 0.16), (0.150, 0.36), (0.0, 0.56), (-0.150, 0.36), (-0.175, 0.16)], 0.050, 24, "xy")
    add(tongue.xform(S.rot_xyz((-137, 0, 0)), (0, -1.590, 3.745)), bone="jaw")                  # แสงพายุในปาก เห็นเมื่ออ้า
    eye = [(-0.185, -0.045), (-0.050, 0.042), (0.095, 0.066), (0.290, 0.165), (0.125, -0.010), (-0.035, -0.066)]
    add(S.slab(eye, 0.06, 24, "xz").xform(S.rot_xyz((0, 0, 42)), (0.462, -1.905, 4.090)), bone="head", **mir)

    # ---------------- งวง: ลอนย่น 8 ท่อน แผ่นเกราะซ้อนด้านหน้า ปลายสองจงอย
    nR, seg = 35, 9
    ts = np.linspace(0, 1, nR)
    TP = S.catmull(TRP, nR)
    TT = S.norm(np.gradient(TP, axis=0))
    rad = np.interp(ts, [0, 0.12, 0.35, 0.6, 0.85, 0.95, 1.0], [0.335, 0.310, 0.250, 0.190, 0.140, 0.138, 0.150])
    wr = np.array([1.0 if i % 2 else 0.915 for i in range(nR)])
    tr = S.loft([dict(c=TP[i], r=(rad[i] * wr[i], rad[i] * wr[i] * 0.94), dir=TT[i], up=(1, 0, 0)) for i in range(nR)], 0, seg, angle=48)
    tr.fslot = [0] * ((nR - 1) * seg) + [0, 1]
    ww = S._chain_weights(np.repeat(ts, seg), TRUNK)
    hd = np.repeat(np.clip(0.5 - ts * 8, 0, 0.5), seg).astype(F)
    tr.w = {**{k: v * (1 - hd) for k, v in ww.items()}, "head": hd}
    shade_ = np.repeat(np.where(np.arange(nR) % 2, 1.0, 0.70), seg)[:, None].astype(F)
    tr.c = tr.c * shade_
    add(tr)
    e, d = TP[-1], TT[-1]
    up = S.norm(np.cross((1, 0, 0), d))
    up = up if up[2] > 0 else -up
    add(sweep([e - d * 0.06 + up * 0.07, e + d * 0.10 + up * 0.13, e + d * 0.24 + up * 0.10, e + d * 0.31 + up * 0.02], (0.085, 0.080, 0.050, 0.012), (0.105, 0.095, 0.060, 0.012), up, 0, seg=6, n=5, bones="trunk8"))
    add(sweep([e - d * 0.06 - up * 0.07, e + d * 0.07 - up * 0.12, e + d * 0.17 - up * 0.08], (0.080, 0.065, 0.012), (0.100, 0.080, 0.012), up, 0, seg=6, n=4, bones="trunk8"))
    for i in range(11):                                                                        # แผ่นเกราะหน้าหัวไล่ลงงวง
        k = 0.015 + 0.085 * i
        p = np.array([np.interp(k, ts, TP[:, c]) for c in range(3)])
        dd = S.norm(np.array([np.interp(k, ts, TT[:, c]) for c in range(3)]))
        nn = S.norm(np.cross((1, 0, 0), dd))
        nn = nn if nn[1] < 0 else -nn
        r = float(np.interp(k, ts, rad))
        L, w = 0.56 - 0.030 * i, 0.50 - 0.030 * i
        o = p + nn * (r * 0.95)
        bn = min(7, int(k * 8))
        nxt = min(7, bn + 1)
        fr = k * 8 - bn
        add(plume([o - dd * L * 0.42 - nn * 0.02, o + nn * 0.045, o + dd * L * 0.36 + nn * 0.060, o + dd * L * 0.62 + nn * 0.075], w, nn, {TRUNK[bn]: 1 - max(0, fr - 0.5), TRUNK[nxt]: max(0, fr - 0.5)} if nxt != bn else TRUNK[bn],
                  n=4, th=0.30, main=20, under=1, prof=(0.75, 1.0, 0.72, 0), off=0.0, c0=0.6))
    # แผ่นหน้าผากสามชั้น กับรอยร้าวทอง
    for (z0, z1, w, lift) in ((4.84, 4.30, 0.56, 0.02), (4.52, 3.98, 0.66, 0.05), (4.20, 3.68, 0.60, 0.07)):
        a = onto(he, (0, -2.3, z0))[0]
        c = onto(he, (0, -2.5, (z0 + z1) / 2))[0]
        z = onto(he, (0, -2.6, z1))[0]
        nn = S.norm(np.cross(z - a, (1, 0, 0)))
        nn = nn if nn[1] < 0 else -nn
        add(plume([a + nn * 0.0, c + nn * (0.03 + lift), z + nn * (0.05 + lift)], w, nn, "head", n=5, th=0.26, main=20, under=1, prof=(0.55, 1.0, 0.92, 0.55, 0), off=0, c0=0.62))
    for pts, w0 in (([(0.02, 4.60), (-0.05, 4.50), (0.045, 4.42), (-0.02, 4.30), (0.075, 4.20), (0.015, 4.08), (0.05, 3.96)], 0.060), ([(-0.02, 4.30), (-0.10, 4.22), (-0.09, 4.13), (-0.17, 4.05)], 0.040), ([(0.075, 4.20), (0.16, 4.15), (0.17, 4.06)], 0.034)):
        n = len(pts)                                                                           # รอยร้าวทองบนแผ่นหน้าผาก
        P = np.array([onto(he, (x, -2.5, z))[0] for x, z in pts], F)
        P = P + S.v3((0, -0.80, 0.55)) * np.interp(P[:, 2], [3.9, 4.6], [0.235, 0.165])[:, None]
        V = []
        for i in range(n):
            t = P[min(n - 1, i + 1)] - P[max(0, i - 1)]
            u = S.norm(np.cross((0, 1.0, 0), t)) * w0 * 0.5 * (1 - 0.8 * i / (n - 1))
            V += [P[i] + u, P[i] - u]
        V = np.asarray(V, F)
        fc = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)]
        fc = [f if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[1] < 0 else tuple(reversed(f)) for f in fc]
        add(S.Chunk(V, fc, 21, np.tile(np.array([0, -0.8, 0.6], F), (2 * n, 1))), bone="head")
    # ---------------- งาแตกกิ่งสองคู่
    big = [(0.36, -1.94, 3.62), (0.52, -2.36, 3.22), (0.74, -2.86, 3.02), (0.90, -3.32, 3.12), (0.88, -3.70, 3.48)]
    add(tusk(big, 0.155, 0.026, n=10, seg=7), bone="head", **mir)
    add(tusk([(0.72, -2.80, 3.03), (0.98, -2.98, 3.08), (1.16, -3.12, 3.32), (1.16, -3.18, 3.62)], 0.090, 0.018, n=6, seg=6, slots=(3, 4, 4)), bone="head", **mir)
    add(tusk([(0.88, -3.24, 3.09), (0.74, -3.46, 3.02), (0.66, -3.70, 3.08)], 0.062, 0.014, n=4, seg=5, slots=(4,)), bone="head", **mir)
    add(tusk([(0.55, -1.72, 3.65), (0.86, -1.94, 3.40), (1.18, -2.18, 3.38), (1.40, -2.34, 3.60), (1.46, -2.38, 3.88)], 0.100, 0.018, n=8, seg=6), bone="head", **mir)
    add(tusk([(1.12, -2.13, 3.37), (1.30, -2.34, 3.28), (1.46, -2.56, 3.36)], 0.055, 0.013, n=4, seg=5, slots=(4,)), bone="head", **mir)
    for c, r, ax in (((0.42, -2.08, 3.50), 0.190, (0.38, -0.84, -0.72)), ((0.62, -1.78, 3.59), 0.128, (0.76, -0.55, -0.55))):       # ปลอกเหงือกแข็งโคนงา
        add(S.lathe([(r * 0.82, -0.07), (r * 1.08, -0.01), (r * 0.98, 0.06), (r * 0.72, 0.09)], 20, 8, c, axis=ax), bone="head", **mir)

    # ---------------- หูพัดขนนก
    U, Vv, N_ = S.norm((0.92, 0.38, 0.0)), S.v3((0, 0, 1)), S.norm((0.38, -0.92, 0.10))
    o = S.v3((0.44, -1.30, 4.14))
    ear = lambda x, z, y=0.0: o + U * x + Vv * z + N_ * y
    for i, (a, L, x0) in enumerate(((78, 0.74, 0.16), (56, 0.94, 0.26), (34, 1.08, 0.34), (12, 1.16, 0.38), (-10, 1.18, 0.38), (-32, 1.16, 0.34), (-54, 1.12, 0.26), (-76, 1.02, 0.16))):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        p = ear(0.06, 0.02)
        dd = U * ca + Vv * sa
        kk = min(1.0, max(0.0, 0.15 + 0.85 * ca))
        add(plume([p + dd * 0.10, p + dd * (0.10 + L * 0.40) + N_ * 0.035, p + dd * (0.10 + L * 0.78) + N_ * 0.02, p + dd * (0.10 + L) - N_ * 0.05], 0.42, N_ + dd * 0.12 + (U * -sa + Vv * ca) * 0.18, ["ear1.L", "ear2.L"], n=5, main=0, under=5, prof=(0.35, 0.80, 1.0, 0.82, 0), th=0.10, t0=0.25, t1=0.25 + 0.6 * kk), **mir)
    for i, (a, L) in enumerate(((66, 0.52), (36, 0.62), (6, 0.66), (-24, 0.66), (-54, 0.62))):                # ขนรองโคนหู
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        dd = U * ca + Vv * sa
        p = ear(0.02, 0.02, 0.055)
        add(plume([p, p + dd * L * 0.55 + N_ * 0.05, p + dd * L], 0.34, N_ + (U * -sa + Vv * ca) * 0.18, "ear1.L", n=4, main=7, tip=6, under=5, prof=(0.5, 1.0, 0.8, 0), th=0.12), **mir)

    # ---------------- หงอนขนยาวลู่หลัง ปลายม้วนเหมือนเมฆ
    for i, (x, sp, y, z, L) in enumerate(((0, 0, -1.30, 4.78, 1.55), (0.16, 0.22, -1.26, 4.74, 1.34), (-0.16, -0.22, -1.26, 4.74, 1.34), (0.28, 0.46, -1.16, 4.62, 1.10), (-0.28, -0.46, -1.16, 4.62, 1.10), (0, 0, -1.04, 4.62, 1.20))):
        p = np.array([x, y, z])
        k = 0.50 - 0.10 * abs(sp) - (0.24 if i == 5 else 0)
        q = [p, p + (sp * L * 0.30, L * 0.30, L * k * 0.62), p + (sp * L * 0.62, L * 0.66, L * k * 0.98), p + (sp * L * 0.80, L * 0.98, L * k * 0.80), p + (sp * L * 0.84, L * 1.04, L * k * 0.56)]
        add(plume(q, 0.27, (0.7 * np.sign(sp), -0.5, 1.0), ["head", "crest1", "crest2"], n=6, main=5 if i else 6, under=7, th=0.16, prof=(0.55, 0.95, 1.0, 0.78, 0.45, 0), t0=0.12, t1=0.95))

    wing(add, b)
    # ---------------- ขนคอฟูสองชั้น
    for r, (z0, y0, L, w, nn) in enumerate(((3.42, -0.92, 0.66, 0.42, 9), (3.70, -1.12, 0.56, 0.36, 8))):
        for i in range(nn):
            a = math.radians(-150 + 300 * i / (nn - 1) if r == 0 else -140 + 280 * i / (nn - 1))
            d = np.array([math.sin(a), math.cos(a) * 0.80, math.cos(a) * 0.60])                     # 0 = ท้ายทอย
            o = np.array([0, y0, z0]) + d * (0.50 if r == 0 else 0.44)
            fl = S.norm(d * 0.55 + np.array([0, 0.62 * max(0, math.cos(a)), -0.85]))
            add(plume([o - fl * 0.08, o + fl * L * 0.5 + d * 0.05, o + fl * L + d * 0.06], w, d, {"neck1": 0.6, "chest": 0.4} if r == 0 else {"neck2": 0.7, "neck1": 0.3}, n=4, main=5, tip=21 if r else 6, prof=(0.6, 1.0, 0.82, 0), th=0.12))
    # ---------------- ขนอกและหลัง
    for r in range(6):
        z = 3.02 - 0.235 * r
        for i in range(4 if r < 4 else 3):
            x = 0.17 + 0.27 * i if r % 2 else 0.30 * i
            y = -1.6 + 0.10 * r + 0.55 * (x / 0.9) ** 2
            if x == 0:
                add(fscale(b, (0, y, z), (0, -0.05, -1), 0.46, 0.38, slot=5, lift=0.060))
            else:
                add(fscale(b, (x, y, z), (0.05, 0.10, -1), 0.46, 0.37, slot=5, tip=6, lift=0.060, shade=1.08 - 0.10 * i), **mir)
    for r in range(6):                                                                         # หลัง
        y = -0.30 + 0.27 * r
        for i in range(3):
            x = 0.16 + 0.27 * i if r % 2 else 0.29 * i
            q = (x, y, 4.0 - 0.30 * r - 0.4 * x)
            if x == 0:
                add(fscale(b, q, (0, 1, -0.4), 0.46, 0.36, slot=5, lift=0.055))
            else:
                add(fscale(b, q, (0.05, 1, -0.45), 0.46, 0.36, slot=5, tip=6, lift=0.055), **mir)
    # ---------------- หางพัดใหญ่
    for i, a in enumerate((0, 13, 26, 39, 52)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        L = 2.60 - 0.20 * i
        d = np.array([sa, ca, -0.10 - 0.05 * i])
        o = np.array([0.05 * i, 1.30 - 0.02 * i, 2.30 - 0.020 * i])
        q = [o, o + d * L * 0.45 + (0, 0, 0.03), o + d * L * 0.80, o + d * L + (0, 0, 0.06)]
        w = (["tail1", "tail2"], 0.2, 0.9) if i == 0 else ({"tailf.L": 0.28 * i if i < 4 else 1.0, "tail2": max(0, 1 - 0.28 * i) if i < 4 else 0.0}, 0, 1)
        add(plume(q, 0.50, (0.14 * (i > 0), 0, 1), w[0], n=6, prof=(0.40, 0.72, 0.95, 1.0, 0.72, 0), vein=0.05, t0=w[1], t1=w[2]), mir=i > 0)
    for i, a in enumerate((0, 20, 40)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        o = np.array([0.09 * i, 1.16, 2.47 - 0.04 * i])
        d = np.array([sa, ca, -0.16])
        add(plume([o, o + d * 0.50 + (0, 0, 0.05), o + d * 0.98], 0.40, (0.2 * (i > 0), 0, 1), "tail1", n=4, main=6, prof=(0.6, 1, 0.8, 0), th=0.12), mir=i > 0)

    ob = m.build(rig)
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=5.0, radius=1.7, eye=4.0, walkSpeed=2.7, attacks=dict(
        trunk=dict(dur=2.30, hit=[1.18], shape="slam", fwd=4.4, range=2.9),
        tusk=dict(dur=2.06, hit=[1.05], shape="arc", range=5.4, arc=150),
        gust=dict(dur=2.52, hit=[1.22, 1.72], shape="arc", range=10.0, arc=150),
        dive=dict(dur=2.80, hit=[1.10], shape="charge", range=16.0, width=3.4, time=0.62),
        featherrain=dict(dur=2.44, hit=[1.05], shape="aoe", range=13.0, count=9, delay=0.9),
        thunder=dict(dur=2.70, hit=[1.47], shape="circle", range=9.0))))
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


def wing(add, body):
    """ปีกซ้าย (สะท้อนไปขวา): ระนาบพักตั้งฉาก ขนห้อยลง ด้านหน้า (-Y) = ใต้ปีก  ด้านหลัง (+Y) = หลังปีก"""
    mir = dict(mir=True)
    s, e, w, h = (S.v3(p) for p in (SH, EL, WR, HA))
    dors = np.array([0, 1.0, 0])
    add(sweep([s, e, w, h, h + (0.24, 0, -0.10)], (0.30, 0.215, 0.140, 0.085, 0.030), (0.30, 0.200, 0.130, 0.080, 0.030), (0, 1, 0), 5, seg=7, n=13, bones=["wing1.L", "wing2.L", "wing3.L"]), **mir)
    lerp = lambda p, q, k: p * (1 - k) + q * k
    # ขนปีกนอก 8
    for i in range(8):
        k = i / 7
        a = -78 + 72 * k ** 1.05
        L = 1.72 + 0.36 * math.sin(math.pi * (0.10 + 0.72 * k))
        p = lerp(w, h, min(1, 0.10 + 0.95 * k)) + (0, 0.03 + 0.006 * i, -0.02)
        d = fan(a)
        q = [p, p + d * L * 0.42 + (0, 0.02, 0.03), p + d * L * 0.78 + (0, 0.05, 0.02), p + d * L + (0, 0.13, -0.05)]
        add(plume(q, 0.40 - 0.05 * k, dors + np.array([0.20, 0, 0.10]), {"wing3.L": 1 - k * 0.0 if False else 0.15, "wing4.L": 0.85}, n=6, prof=(0.36, 0.76, 0.98, 1.0, 0.70, 0), vein=0.060), **mir)
    # ขนปีกใน 7
    for i in range(7):
        k = i / 6
        a = -98 + 16 * k
        L = 1.62 + 0.18 * k
        p = lerp(e, w, 0.04 + 0.92 * k) + (0, 0.05, -0.04)
        d = fan(a)
        q = [p, p + d * L * 0.42 + (0, 0.03, 0), p + d * L * 0.78 + (0, 0.06, 0), p + d * L + (0.03, 0.13, 0)]
        add(plume(q, 0.40, dors + np.array([0.22, 0, 0]), {"wing2.L": 0.35, "wingS.L": 0.65}, n=6, prof=(0.40, 0.80, 1.0, 0.98, 0.70, 0), vein=0.055), **mir)
    # ขนโคนปีก 4
    for i in range(4):
        k = i / 3
        p = lerp(s, e, 0.22 + 0.72 * k) + (0, 0.10, -0.08)
        d = fan(-112 + 12 * k)
        L = 1.10 + 0.42 * k
        q = [p, p + d * L * 0.5 + (0, 0.05, 0), p + d * L + (0, 0.14, 0)]
        add(plume(q, 0.42, dors + np.array([0.25, 0, 0]), {"wing1.L": 0.75, "wing2.L": 0.25 * k, "chest": 0.25 * (1 - k)}, n=5, prof=(0.45, 0.9, 1.0, 0.75, 0), vein=0.05), **mir)
    # ขนคลุมหลังปีก 2 ชั้น + ใต้ปีก 1 ชั้น
    line = S.catmull([lerp(s, e, 0.25), e, lerp(e, w, 0.5), w, h], 40)
    at = lambda k: np.array([np.interp(k, np.linspace(0, 1, 40), line[:, c]) for c in range(3)])

    def bw(k):
        x = k * 4
        if x < 1:
            return {"wing1.L": 1 - 0.5 * x, "wing2.L": 0.5 * x}
        if x < 3:
            u = (x - 1) / 2
            return {"wing1.L": 0.5 * max(0, 1 - 4 * u), "wing2.L": 1 - 0.5 * max(0, 1 - 4 * u) - 0.5 * max(0, 4 * u - 3), "wing3.L": 0.5 * max(0, 4 * u - 3)}
        return {"wing2.L": 0.5 * max(0, 1 - 2 * (x - 3)), "wing3.L": 1 - 0.5 * max(0, 1 - 2 * (x - 3))}
    for (cnt, L, wd, y, dz, main, tp, under) in ((13, 0.92, 0.36, 0.13, 0.00, 6, 21, 7), (11, 0.56, 0.34, 0.18, 0.08, 5, 6, 7)):
        for i in range(cnt):
            k = (i + 0.4) / cnt
            a = -106 + 34 * k + 42 * max(0, k - 0.70) / 0.30
            p = at(k) + (0, y, dz)
            d = fan(a)
            LL = L * (0.86 + 0.24 * math.sin(math.pi * k))
            add(plume([p, p + d * LL * 0.5 + (0, 0.06, 0), p + d * LL + (0, 0.06, 0)], wd, dors + np.array([0.22, 0, 0]), bw(k), n=4, main=main, tip=tp, under=under, prof=(0.6, 1.0, 0.84, 0), th=0.12), **mir)
    for i in range(11):
        k = (i + 0.4) / 11
        a = -104 + 34 * k + 42 * max(0, k - 0.70) / 0.30
        p = at(k) + (0, -0.10, 0.02)
        d = fan(a)
        LL = 0.62 * (0.86 + 0.24 * math.sin(math.pi * k))
        add(plume([p, p + d * LL * 0.5 + (0, -0.04, 0), p + d * LL], 0.36, -dors + np.array([0.20, 0, 0]), bw(k), n=4, main=7, tip=6, under=7, prof=(0.6, 1.0, 0.84, 0), th=0.12), **mir)
    # สายฟ้าใต้ปีก: เส้นหักไล่จากไหล่ถึงข้อปีก แตกแขนงลงขน
    jag = (0.00, -0.13, 0.06, -0.05, 0.11, -0.02, -0.12, 0.05, -0.03, 0.12, 0.01, -0.10, 0.04, -0.04, 0.03)
    run_ = (0.02, 0.07, 0.10, 0.19, 0.24, 0.33, 0.37, 0.41, 0.52, 0.56, 0.66, 0.70, 0.74, 0.85, 0.95)
    Z = [at(k) + S.v3((0, -0.20 + 0.06 * k, -0.16 + z)) for k, z in zip(run_, jag)]

    def bolt(P, K, w0, w1):
        n = len(P)
        V, W = [], {}
        for i, q in enumerate(P):
            t = P[min(n - 1, i + 1)] - P[max(0, i - 1)]
            u = S.norm(np.cross((0, 1.0, 0), t)) * (w0 + (w1 - w0) * i / (n - 1)) * 0.5
            V += [q + u, q - u]
            for bn, a in bw(K[i]).items():
                W.setdefault(bn, np.zeros(2 * n, F))[2 * i:2 * i + 2] = a
        V = np.asarray(V, F)
        fc = []
        for i in range(n - 1):
            f = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)
            fc.append(f if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[1] < 0 else tuple(reversed(f)))
        add(S.Chunk(V, fc, 24, np.tile(np.array([0, -1, 0], F), (2 * n, 1)), weights=W), **mir)
    bolt(Z, run_, 0.115, 0.030)
    for i, (dx, L) in ((1, (0.10, 0.40)), (6, (-0.06, 0.50)), (11, (0.16, 0.42)), (4, (0.12, -0.20)), (9, (0.10, -0.18))):      # แขนงสายฟ้า
        o, k = Z[i], run_[i]
        bolt([o, o + S.v3((dx * 0.9, -0.01, -L * 0.42)), o + S.v3((dx * 0.2, -0.01, -L * 0.62)), o + S.v3((dx * 1.5, 0, -L))], [k] * 4, 0.060, 0.008)
    # เดือยข้อปีก กับขนนิ้วหัวแม่มือ
    add(tusk([w + (0, 0, 0.06), w + (0.06, -0.06, 0.26), w + (0.24, -0.10, 0.40)], 0.080, 0.014, n=4, seg=5, slots=(3, 4), belly=0), bone="wing3.L", **mir)
    for i in range(2):
        p = lerp(w, h, 0.15 + 0.35 * i) + (0, 0, 0.04)
        d = fan(24 - 12 * i)
        add(plume([p, p + d * 0.32 + (0, 0.03, 0.02), p + d * 0.62 + (0, 0.08, 0)], 0.20, dors, "wing3.L", n=4, main=6, prof=(0.6, 1, 0.75, 0), th=0.14), **mir)
    # ---------------- บ่าม้วนเป็นก้อนเมฆ มีแสงพายุอยู่กลางก้นหอย
    nr = S.norm((0.42, -0.62, 0.62))
    u = S.norm(np.cross((0, 0, 1), nr))
    v = np.cross(nr, u)
    for (c, R0, a0, turn, ra, bn) in (((0.86, -0.42, 3.62), 0.46, 150, -520, 0.135, {"chest": 0.45, "wing1.L": 0.55}), ((1.34, -0.18, 3.86), 0.31, 160, -470, 0.095, {"chest": 0.1, "wing1.L": 0.9})):
        P = spiral(c, u, v, nr, R0, R0 * 0.16, a0, turn, 18, rise=0.10)
        lead = P[0] + (P[0] - P[1]) * 2.0 + S.v3((0, 0.22, -0.06))
        add(sweep(np.concatenate([[lead], P]), (0.02, ra * 0.8, ra, ra, ra * 0.85, ra * 0.62, ra * 0.40), (0.02, ra, ra * 1.25, ra * 1.25, ra * 1.1, ra * 0.8, ra * 0.5), nr, 6, seg=6, n=20, bones=bn, angle=60, shade=(0.6, 0.8, 1, 1, 1, 0.95, 0.9)), **mir)
        add(S.lathe([(0.0, 0.05), (R0 * 0.26, 0.02), (R0 * 0.30, -0.03)], 24, 7, tuple(S.v3(c) + nr * 0.05), axis=tuple(nr)), bone=bn, **mir)


def to_ypr(X):
    """เมทริกซ์หมุน -> (yaw, pitch, roll) แบบเดียวกับ A.ypr"""
    return (math.degrees(math.atan2(-X[0, 1], X[1, 1])), math.degrees(math.asin(max(-1, min(1, X[2, 1])))), -math.degrees(math.atan2(-X[2, 0], X[2, 2])))


class Storm(A.Beast):
    """Beast + กระดูกลูกใต้ขา (กรงเล็บเกาะพื้น/งอเองตามเท้า) + แรงเหวี่ยงตามของหงอน หู หาง"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)

        def under(n):
            q = self.parent[n]
            while q:
                if q in self.legbone:
                    return n not in self.legbone
                q = self.parent[q]
            return False
        self.sub = [n for n in self.order if under(n)]
        self.main = [n for n in self.order if n not in self.sub]

    def floor(self, c, fk):
        """งวงไม่ทะลุพื้น: ไล่จากโคนไปปลาย ข้อไหนจะจมก็หมุนท่อนนั้นขึ้นพอดีแตะพื้น (งวงจึงแนบและไถไปกับพื้นเอง)"""
        rg, c = self.rig, {**self.base, **c}
        D, P, prev = A.ypr(*c["rrot"]), A._rfu(c["root"]), "root"
        P = P + D @ rg.head("root")
        half = {"spine": "chest", "chest": "chest", "neck1": "neck", "neck2": "neck"}
        for n in ("hips", "spine", "chest", "neck1", "neck2", "head"):
            P = P + D @ (rg.head(n) - rg.head(prev))
            if n == "hips":
                P, D = P + D @ A._rfu(c["body"]), D @ A.ypr(*c["brot"])
            else:
                D = D @ A.ypr(*(np.asarray(c[half[n]], float) / 2 if n in half else c["head"]))
            if "@" + n in fk:
                D = D @ A.ypr(*fk["@" + n])
            prev = n
        fk, w, nt = dict(fk), c["wave"], len(TRUNK)
        for i, n in enumerate(TRUNK):
            P = P + D @ (rg.head(n) - rg.head(prev))
            a, g = 2 * math.pi * (w[2] - i * 0.16), 0.45 + 0.75 * i / nt
            B = D @ A.ypr(c["tail"][0] / nt + w[0] * g * math.sin(a), c["tail"][1] / nt + w[1] * g * math.sin(a + 1.1), 0)
            d = B @ A.ypr(*fk.get("@" + n, (0, 0, 0)))
            v = d @ (rg.tail(n) - rg.head(n))
            L, low = float(np.linalg.norm(v)), TRR[i]
            if P[2] + v[2] < low:
                dz = float(np.clip(low - P[2], -0.985 * L, 0.985 * L))
                h = np.array([v[0], v[1], 0.0])
                if np.linalg.norm(h) < 0.12 * L:
                    h = h + (D @ np.array([0, -1.0, 0])) * np.array([1, 1, 0]) * 0.5 * L
                t = A._n(h) * math.sqrt(L * L - dz * dz) + np.array([0, 0, dz])
                d = A._align(v / L, t / L) @ d
                fk["@" + n] = to_ypr(B.T @ d)
            D, prev = d, n
        return fk

    def solve(self, c, fk=None):
        fk = self.floor(c, fk or {})
        full, self.order = self.order, self.main
        try:
            out, loc = super().solve(c, fk)
        finally:
            self.order = full
        for n in self.sub:
            v = c.get(n[-1], (0, 0, 0, 0))                                                      # ขา "L"/"R"
            up = min(1.0, max(0.0, max(0.0, v[2]) / 0.40 - 0.45) / 0.55)
            up = up * up * (3 - 2 * up)
            back = n.startswith("toeB")
            e = np.array([0, -v[3] * (1 - 0.6 * up) + (-40 if back else 22) * up, 0]) + np.asarray(fk.get("@" + n, (0, 0, 0)), float)
            R0 = self.rig.rest[n]
            out[n] = R0.T @ A.ypr(*e) @ R0
        return out, loc

    @staticmethod
    def follow(fr, loop=False, k=70.0, d=6.5):
        """สปริงหน่วง: หงอน/หู ตามหัว  หางตามสะโพก  เติมลงใน fk"""
        def sig(c):
            hy = c["rrot"][0] + c["brot"][0] + c["chest"][0] + c["neck"][0] + c["head"][0]
            hp = c["rrot"][1] + c["brot"][1] + c["chest"][1] + c["neck"][1] + c["head"][1]
            lift = (c["root"][2] + c["body"][2]) * 45
            return np.array([hy, hp - lift * 0.4, c["rrot"][0] + c["brot"][0], c["rrot"][1] + c["brot"][1] + lift])
        tgt = [sig(c) for c, _ in fr]
        y, v, dt = tgt[0].copy(), np.zeros(4), 1 / A.FPS
        for rep_ in range(3 if loop else 1):
            for i, (c, fk) in enumerate(fr):
                for _ in range(4):
                    v += (k * (tgt[i] - y) - d * v) * dt / 4
                    y += v * dt / 4
                if rep_ < (2 if loop else 0):
                    continue
                o = np.clip(y - tgt[i], -40, 40)

                def ad(n, yaw, pit, rol=0.0):
                    q = fk.get("@" + n, (0, 0, 0))
                    fk["@" + n] = (q[0] + yaw, q[1] + pit, q[2] + rol)
                ad("crest1", o[0] * 0.35, o[1] * 0.40)
                ad("crest2", o[0] * 0.55, o[1] * 0.65)
                for sd, x in ((".L", 1), (".R", -1)):
                    ad("ear1" + sd, o[0] * 0.30, 0, -o[1] * 0.45 * x)
                    ad("ear2" + sd, o[0] * 0.45, 0, -o[1] * 0.55 * x)
                    ad("tailf" + sd, o[2] * 0.2, o[3] * 0.10)
                ad("tail1", o[2] * 0.40, o[3] * 0.30)
                ad("tail2", o[2] * 0.55, o[3] * 0.40)
        return fr

    def play(self, name, keys, over=None, loop=False):
        ks, cur = [], dict(self.base)
        for t, e, d, _ in keys:
            cur = {**cur, **d}
            ks.append((t, e, cur, {}))
        nf = max(1, round(ks[-1][0] * A.FPS))
        fr = []
        for f in range(nf + 1):
            t = ks[-1][0] * f / nf
            c, _ = self._sample(ks, t)
            c = dict(over(t, dict(c))) if over else dict(c)
            fr.append((c, dict(c.pop("fk", {}))))
        return self.bake(name, self.follow(fr, loop))


def wg(sd, up=0, back=0, elbow=0, hand=0, fan=0, sec=0, twist=0, tip=0, dih=0):
    """ปีกข้างเดียว (องศา): up ยกโคน  back ลู่หลัง  elbow/hand พับข้อ(-)  fan หุบขนนอก(-)  sec หมุนขนใน  twist+ ขนลู่ไปหลัง (ท่าร่อน)  tip ปลายปีกลู่หลัง  dih ยก(+)/กด(-) ทั้งปีกหลังพลิกแล้ว"""
    x = 1 if sd == ".L" else -1
    w1 = (back * x, twist, up * x) if dih == 0 else to_ypr(A.ypr(0, 0, dih * x) @ A.ypr(back * x, twist, up * x))
    return {"@wing1" + sd: w1, "@wing2" + sd: (tip * 0.6 * x, 0, elbow * x), "@wing3" + sd: (tip * 0.4 * x, 0, hand * x), "@wing4" + sd: (0, 0, fan * x), "@wingS" + sd: (0, 0, sec * x)}


# น้ำหนักกระจายมุมงวง 8 ท่อน: โคน กลาง ปลาย
TW = np.array([[0.42, 0.34, 0.18, 0.06, 0, 0, 0, 0], [0, 0.08, 0.20, 0.26, 0.26, 0.20, 0, 0], [0, 0, 0, 0, 0.08, 0.22, 0.35, 0.35]])


def trunk(root=0, mid=0, tip=0, yroot=0, ymid=0, ytip=0):
    """งวง (องศา): pitch- = ยกไปข้างหน้าแล้วขึ้น  pitch+ = ม้วนเข้าหาตัว  yaw+ = ซ้าย"""
    pi = np.array([root, mid, tip]) @ TW
    ya = np.array([yroot, ymid, ytip]) @ TW
    return {"@" + n: (float(ya[i]), float(pi[i]), 0) for i, n in enumerate(TRUNK)}


def ears(flare=0, droop=0, tipb=0):
    """หู: flare+ = กางออกหน้า  flare- = ลู่หลัง  droop+ = ตก"""
    o = {}
    for sd, x in ((".L", 1), (".R", -1)):
        o["@ear1" + sd] = (-flare * x, 0, -droop * x)
        o["@ear2" + sd] = ((-flare * 0.35 + tipb) * x, 0, -droop * 0.4 * x)
    return o


# ท่าปีก (up, back, elbow, hand, fan, sec, twist, tip)
MANT = (22, 22, -50, -15, -32, 22, 0, 0)
FOLDW = (6, 46, -72, -8, -54, 34, 0, 0)
HIGHW = (48, 14, 12, 12, 14, 8, 6, 8)
WIDE = (20, 2, 2, 2, 6, 2, 0, 0)
GLIDE = (6, 14, 4, 0, 2, 0, 76, 6)
CLAP = (-2, -64, -14, -6, -2, 0, -14, -20)
TUCK = (18, 50, -34, -12, -42, 6, 60, 0)
COCO = (6, -98, -30, -10, -44, 0, 0, -48)
DROOP = (-22, 30, -34, -14, -18, 16, 30, 10)
# ท่างวง (root, mid, tip, yroot, ymid, ytip)
REST = (0, 0, 0, 0, 0, 0)
CURL = (-14, 105, 70, 0, 0, 0)
UPS = (-178, 44, -84, 0, 0, 0)
LAGW = {"wing1": 0.0, "wing2": 0.030, "wing3": 0.050, "wing4": 0.075, "wingS": 0.055}


def animate(rig):
    r = Storm(rig, ["hips", "spine", "chest"], {"L": ("leg1.L", "leg2.L", "leg3.L"), "R": ("leg1.R", "leg2.R", "leg3.R")}, neck=["neck1", "neck2", "head"], jaw="jaw", tail=TRUNK)
    K, sin, cos, pi2 = A.K, math.sin, math.cos, 2 * math.pi
    stand = dict(root=(0, 0, 0), rrot=(0, 0, 0), body=(0, 0, -0.10), brot=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 6, 0), jaw=(2,), L=(0, 0, 0, 0), R=(0, 0, 0, 0))

    def pose(w, tk, e, wr=None):
        o = {**wg(".L", *w), **wg(".R", *(wr or w)), **trunk(*tk), **ears(*e)}
        return o

    # ---- วนลูป
    def idle(p):
        a = pi2 * p
        w = np.array(MANT) + (2.5 * sin(a), 2 * sin(a + 0.4), -3 * sin(a - 0.5), -2 * sin(a - 0.9), -3 * sin(a - 1.3), 0, 0, 0)
        fl = max(0, sin(a + 0.9)) ** 6
        return dict(stand, body=(0.02 * sin(a), 0, -0.10 - 0.035 * (0.5 + 0.5 * sin(a))), brot=(1.0 * cos(a), 0.8 * sin(a), 0), chest=(0, -2.0 * sin(a), 0), neck=(3 * cos(a), 2 * sin(a + 0.6), 0), head=(3 * cos(a - 0.5), 6 + 1.5 * sin(a + 1), 1.5 * sin(a)),
                    jaw=(4 + 3 * sin(a),), wave=(5.0, 3.6, p), fk=pose(w, (-6, 4, -10 * sin(a), 0, 0, 0), (-24 + 20 * fl, 2 + 2 * sin(a), 0)))

    def walk(p):
        a = pi2 * p
        d = dict(stand)
        for k, ph in (("L", 0.0), ("R", 0.5)):
            st = A.step((p + ph) % 1, 1.72, 0.52, 0.58, 34)
            d[k] = (st[0] + (0.10 if k == "L" else -0.10), st[1], st[2], st[3])
        bob = cos(2 * a - 0.7)
        w = np.array(MANT) + (5 * sin(2 * a - 0.3), 3 * sin(2 * a - 0.6), -6 * sin(2 * a - 1.0), -4 * sin(2 * a - 1.4), -5 * sin(2 * a - 1.8), 0, 0, 0)
        sw = 4 * sin(a)
        d.update(body=(0.13 * sin(a - 0.35), 0, -0.17 + 0.075 * bob), brot=(-6 * cos(a), 3 + 1.5 * sin(2 * a), 5 * sin(a - 0.35)), chest=(8 * cos(a), 1.5 * sin(2 * a + 0.8), -4 * sin(a - 0.35)),
                 neck=(-3 * cos(a), 5 - 4 * sin(2 * a + 0.4), 0), head=(-2 * cos(a - 0.4), 8 + 3 * sin(2 * a + 1.2), -2 * sin(a)), jaw=(5 + 3 * sin(2 * a),), wave=(9, 4, p),
                 fk={**pose(w, (-8, 4, -8, 6 * sin(a + 0.4), 0, 0), (-18 + 9 * sin(2 * a + 0.8), 0, 0)), "@tail1": (6 * cos(a - 0.6), 2 * sin(2 * a), 0), "@tail2": (8 * cos(a - 1.2), 3 * sin(2 * a - 0.6), 0)})
        d["fk"]["@wing1.L"] = tuple(np.add(d["fk"]["@wing1.L"], (0, 0, sw)))
        d["fk"]["@wing1.R"] = tuple(np.add(d["fk"]["@wing1.R"], (0, 0, sw)))
        return d
    for nm, dur, fn in (("idle", 2.5, idle), ("move", 1.1, walk)):
        r.func(nm, dur, fn)

    # ---- ครั้งเดียว: ราง body / ปีก / งวง / หู แยกกัน ข้อปลายหน่วงเวลาเอง
    def act(name, keys, wings, trk, er, wr=None, tr_lag=0.011, life=1.0, shake=None, wave=(3.0, 2.0)):
        nine = lambda ks: [(k[0], tuple(k[1]) + (0,) * (9 - len(k[1]))) + tuple(k[2:]) for k in ks]
        fw, ft, fe = A.keyed(*nine(wings)), A.keyed(*trk), A.keyed(*er)
        fr_ = A.keyed(*nine(wr)) if wr else fw
        end = keys[-1][0]
        lf = A.keyed(*life) if isinstance(life, tuple) else (lambda t: life)

        def over(t, c):
            g = lf(t)
            fk = {}
            for sd, fn in ((".L", fw), (".R", fr_)):
                for b, lg in LAGW.items():
                    q = max(0, min(end, t - lg * min(1, (end - t) * 6)))
                    fk["@" + b + sd] = wg(sd, *fn(q))["@" + b + sd]
            for i, n in enumerate(TRUNK):
                q = max(0, min(end, t - tr_lag * i * min(1, (end - t) * 6)))
                fk["@" + n] = trunk(*ft(q))["@" + n]
            fk.update(ears(*fe(t)))
            if shake:
                t0, t1, amp = shake
                if t0 < t < t1:
                    k = amp * min(1, (t - t0) / 0.15) * min(1, (t1 - t) / 0.12)
                    c["head"] = tuple(np.asarray(c["head"]) + (k * 1.6 * sin(t * 58), k * sin(t * 71), k * 0.8 * sin(t * 49)))
                    for sd, x in ((".L", 1), (".R", -1)):
                        for b, m_ in (("wing2", 1.0), ("wing4", 1.8)):
                            v = fk["@" + b + sd]
                            fk["@" + b + sd] = (v[0], v[1], v[2] + x * m_ * k * sin(t * 64 + m_))
                        v = fk["@ear2" + sd]
                        fk["@ear2" + sd] = (v[0] + 5 * k * sin(t * 60 + x), v[1], v[2])
            c["wave"] = (wave[0] * g, wave[1] * g, (t * 0.55) % 1)
            c["fk"] = fk
            return c
        return r.play(name, keys, over)
    E0 = (-24, 2, 0)

    # งวงฟาด: ยกงวงโค้งข้ามหัว ค้าง แล้วหวดลงพื้นตรงหน้า
    act("trunk", [
        K(0, base=stand),
        K(0.34, "io", body=(0, -0.10, -0.24), brot=(0, 6, 0), neck=(0, 10, 0), head=(0, 12, 0)),
        K(0.80, "out", body=(0, -0.40, -0.02), brot=(0, -13, 0), chest=(0, -8, 0), neck=(0, -10, 0), head=(0, -1, 0), jaw=(18,), L=(-0.06, 0.30, 0, 0), R=(0.06, -0.12, 0, 0)),
        K(1.04, "lin", body=(0, -0.46, 0.0), brot=(0, -15, 0), neck=(0, -13, 0), jaw=(24,)),
        K(1.15, "in", root=(0, 0.30, 0), body=(0, 0.34, -0.56), brot=(0, 13, 0), chest=(0, 8, 0), neck=(0, 16, 0), head=(0, 6, 0), jaw=(8,)),
        K(1.24, "out", body=(0, 0.36, -0.64), brot=(0, 15, 0), neck=(0, 19, 0)),
        K(1.62, "io", body=(0, 0.26, -0.50), neck=(0, 14, 0)),
        K(2.30, "io", base=stand),
    ], wings=[(0, MANT), (0.34, FOLDW), (0.80, (40, 26, -14, 4, 4, 10, 8, 6), "out"), (1.04, (44, 28, -10, 6, 6, 10, 8, 6), "lin"), (1.17, (-6, 4, -8, -8, -4, 0, 20, -6), "in"), (1.62, (2, 22, -26, -12, -16, 8, 10, 0)), (2.30, MANT)],
       trk=[(0, REST), (0.34, (-20, 60, 40, 0, 0, 0)), (0.80, (-212, 10, -44, 0, 0, 0), "out"), (1.04, (-226, 4, -58, 0, 0, 0), "lin"), (1.13, (-78, -34, 44, 0, 0, 0), "in"), (1.30, (-74, -26, 62, 0, 0, 0), "out"), (1.62, (-70, -26, 60, 0, 0, 0)), (2.0, (-30, 16, 30, 0, 0, 0)), (2.30, REST)],
       er=[(0, E0), (0.80, (24, -6, 0), "out"), (1.04, (30, -8, 0)), (1.18, (-40, 8, 0), "in"), (2.30, E0)], shake=(0.80, 1.06, 0.8))

    # งาเสย: ก้มบิดขวา ม้วนงวงเก็บ แล้วเสยจากขวาล่างขึ้นซ้าย
    act("tusk", [
        K(0, base=stand),
        K(0.30, "io", body=(0, -0.08, -0.16), brot=(4, 2, 0), neck=(8, 4, 0)),
        K(0.72, "out", body=(-0.12, -0.24, -0.44), brot=(-13, 8, -7), chest=(-17, 5, -5), neck=(-34, 20, -8), head=(-12, 12, -14), jaw=(4,), L=(-0.05, 0.36, 0, 0), R=(0.12, -0.20, 0, 0)),
        K(0.94, "lin", body=(-0.14, -0.28, -0.47), neck=(-37, 21, -9)),
        K(1.06, "in", root=(0, 0.42, 0), body=(0.10, 0.26, -0.24), brot=(9, 0, 5), chest=(13, -2, 6), neck=(26, 2, 12), head=(16, -4, 14), jaw=(20,)),
        K(1.18, "out", root=(0, 0.40, 0), body=(0.13, 0.20, -0.06), brot=(15, -8, 7), chest=(19, -8, 8), neck=(38, -14, 12), head=(18, -9, 14)),
        K(1.44, "io", body=(0.10, 0.10, -0.12), neck=(36, -12, 10), jaw=(10,)),
        K(2.06, "io", base=stand),
    ], wings=[(0, MANT), (0.72, (14, 40, -50, -8, -34, 20, 6, 0), "out"), (0.94, (16, 42, -52, -8, -34, 20, 6, 0)), (1.08, (40, 2, -8, 4, 2, 6, 0, 0), "in"), (1.44, (30, 10, -22, -4, -10, 10, 0, 0)), (2.06, MANT)],
       wr=[(0, MANT), (0.72, (44, 24, -12, 2, 0, 8, 6, 4), "out"), (0.94, (47, 26, -10, 2, 0, 8, 6, 4)), (1.08, (4, 34, -30, -8, -20, 10, 16, 0), "in"), (1.44, (8, 30, -36, -10, -24, 14, 10, 0)), (2.06, MANT)],
       trk=[(0, REST), (0.72, (6, 128, 90, 6, 0, 0), "out"), (0.94, (8, 132, 96, 6, 0, 0)), (1.08, (-40, 60, 60, -20, -30, 0), "in"), (1.26, (-78, -20, -30, 10, 30, 10), "out"), (1.50, (-50, -10, -20, 6, 12, 0)), (2.06, REST)],
       er=[(0, E0), (0.72, (-46, 6, 0), "out"), (1.08, (30, -6, 0), "in"), (1.44, (10, 0, 0)), (2.06, E0)])

    # พายุปีก: กางสูงให้เห็นสายฟ้าใต้ปีก แล้วโบกเข้าหน้าสองระลอก
    act("gust", [
        K(0, base=stand),
        K(0.36, "io", body=(0, 0.04, -0.34), brot=(0, 8, 0), neck=(0, 12, 0), head=(0, 10, 0)),
        K(0.86, "out", body=(0, -0.34, 0.04), brot=(0, -16, 0), chest=(0, -10, 0), neck=(0, -10, 0), head=(0, -2, 0), jaw=(14,), L=(-0.10, 0.24, 0, 0), R=(0.10, -0.24, 0, 0)),
        K(1.10, "lin", body=(0, -0.38, 0.06), brot=(0, -18, 0), jaw=(20,)),
        K(1.23, "in", root=(0, 0.16, 0), body=(0, 0.22, -0.34), brot=(0, 11, 0), chest=(0, 8, 0), neck=(0, 12, 0), head=(0, 0, 0), jaw=(30,)),
        K(1.34, "out", body=(0, 0.26, -0.40), brot=(0, 13, 0)),
        K(1.60, "io", body=(0, -0.10, -0.10), brot=(0, -6, 0), chest=(0, -3, 0), neck=(0, 0, 0)),
        K(1.73, "in", body=(0, 0.20, -0.32), brot=(0, 9, 0), chest=(0, 6, 0), neck=(0, 10, 0)),
        K(1.84, "out", body=(0, 0.22, -0.35), brot=(0, 10, 0), jaw=(16,)),
        K(2.52, "io", base=stand),
    ], wings=[(0, MANT), (0.36, (-10, 14, -30, -10, -20, 10, 14, 0)), (0.86, (44, 18, 8, 10, 14, 8, 4, 10), "out"), (1.10, (48, 22, 10, 12, 16, 8, 4, 12), "lin"), (1.23, (2, -58, -6, 0, 6, 0, -24, -22), "in"), (1.36, (-8, -70, -12, -6, 0, 0, -22, -14), "out"),
              (1.60, (34, 8, 4, 8, 10, 6, 0, 6)), (1.73, (0, -54, -8, 0, 4, 0, -22, -20), "in"), (1.86, (-8, -64, -14, -6, 0, 0, -20, -12), "out"), (2.52, MANT)],
       trk=[(0, REST), (0.36, (-10, 40, 30, 0, 0, 0)), (0.86, (-96, 96, 70, 0, 0, 0), "out"), (1.10, (-104, 104, 76, 0, 0, 0)), (1.24, (-58, -16, -10, 0, 0, 0), "in"), (1.60, (-66, 50, 30, 0, 0, 0)), (1.74, (-54, -14, -8, 0, 0, 0), "in"), (2.52, REST)],
       er=[(0, E0), (0.86, (34, -10, 0), "out"), (1.10, (38, -12, 0)), (1.24, (-34, 6, 0), "in"), (1.60, (10, 0, 0)), (1.74, (-30, 6, 0), "in"), (2.52, E0)], shake=(0.84, 1.12, 0.9))

    # โฉบ: ย่อ กระโดดลอย ลู่ปีกพุ่งต่ำ งานำหน้า แล้วกางปีกเบรก
    act("dive", [
        K(0, base=stand),
        K(0.42, "io", body=(0, -0.20, -0.66), brot=(0, 6, 0), neck=(0, 6, 0), head=(0, 6, 0), jaw=(4,)),
        K(0.56, "lin", body=(0, -0.22, -0.70)),
        K(0.84, "out", root=(0, -0.10, 1.30), body=(0, 0, 0), brot=(0, -12, 0), chest=(0, -6, 0), neck=(0, 8, 0), head=(0, 10, 0), L=(0, -0.46, 0.55, 60), R=(0, -0.60, 0.45, 65), jaw=(14,)),
        K(1.00, "io", root=(0, -0.10, 1.36), brot=(0, 4, 0), neck=(0, 16, 0)),
        K(1.12, "in", root=(0, 0.45, -0.20), brot=(0, 26, 0), chest=(0, 6, 0), neck=(0, -6, 0), head=(0, -14, 0), jaw=(26,), L=(0.04, -1.25, 1.55, 95), R=(-0.04, -1.32, 1.50, 95)),
        K(1.72, "lin", root=(0, 0.55, -0.30), brot=(0, 24, 0)),
        K(1.90, "out", root=(0, 0.50, 0.34), brot=(0, -20, 0), chest=(0, -8, 0), neck=(0, 10, 0), head=(0, 6, 0), L=(0.05, 0.20, 0.34, -16), R=(-0.05, 0.05, 0.40, -16), jaw=(12,)),
        K(2.06, "in", root=(0, 0.36, 0), body=(0, 0, -0.62), brot=(0, 6, 0), chest=(0, 4, 0), neck=(0, 16, 0), L=(0.05, 0.10, 0, 0), R=(-0.05, -0.10, 0, 0)),
        K(2.24, "out", body=(0, 0, -0.52)),
        K(2.80, "io", base=stand),
    ], wings=[(0, MANT), (0.42, (44, 22, 0, 6, 8, 6, 10, 6)), (0.56, (48, 24, 4, 8, 10, 6, 10, 6)), (0.72, (-24, -6, -4, -6, 0, 0, 40, 0), "in"), (0.94, (34, 10, 6, 8, 8, 4, 60, 6), "io"), (1.12, (14, 40, -20, -8, -26, 0, 74, 4), "in"), (1.72, (10, 42, -20, -8, -26, 0, 74, 4), "lin"),
              (1.90, (30, -14, 8, 8, 12, 6, 6, -6), "out"), (2.08, (-10, -10, -10, -8, 0, 4, 20, 0), "in"), (2.80, MANT)],
       trk=[(0, REST), (0.42, (0, 60, 40, 0, 0, 0)), (0.84, (-20, 30, 30, 0, 0, 0)), (1.12, (46, 26, -16, 0, 0, 0), "in"), (1.72, (50, 28, -12, 0, 0, 0)), (1.92, (-70, 10, 40, 0, 0, 0), "out"), (2.12, (-30, 40, 30, 0, 0, 0)), (2.80, REST)],
       er=[(0, E0), (0.56, (-10, 0, 0)), (1.12, (-58, -4, 0), "in"), (1.72, (-58, -4, 0)), (1.92, (30, -8, 0), "out"), (2.80, E0)], shake=(1.16, 1.70, 0.45), wave=(3, 5))

    # ฝนขนนก: ห่อปีกเป็นดักแด้ รวบแรง แล้วสะบัดกางขึ้นฟ้า
    act("featherrain", [
        K(0, base=stand),
        K(0.50, "io", body=(0, -0.06, -0.44), brot=(0, 9, 0), chest=(0, 8, 0), neck=(0, 22, 0), head=(0, 18, 0), jaw=(0,)),
        K(0.92, "lin", body=(0, -0.08, -0.50), brot=(0, 11, 0), neck=(0, 26, 0)),
        K(1.03, "in", body=(0, 0.02, 0.10), brot=(0, -12, 0), chest=(0, -8, 0), neck=(0, -10, 0), head=(0, -6, 0), jaw=(32,), L=(-0.08, 0.12, 0, 0), R=(0.08, -0.12, 0, 0)),
        K(1.14, "out", body=(0, 0.02, 0.14), brot=(0, -14, 0), neck=(0, -14, 0), head=(0, -8, 0)),
        K(1.72, "lin", body=(0, 0, 0.06), brot=(0, -11, 0), neck=(0, -11, 0), jaw=(26,)),
        K(2.44, "io", base=stand),
    ], wings=[(0, MANT), (0.50, COCO, "io"), (0.92, (5, -102, -33, -12, -48, 0, 0, -52), "lin"), (1.03, (42, 0, 8, 8, 10, 6, 0, 0), "in"), (1.16, (44, 6, 10, 12, 16, 8, 2, 4), "out"), (1.72, (38, 6, 6, 8, 12, 6, 2, 4)), (2.44, MANT)],
       trk=[(0, REST), (0.50, (20, 120, 90, 0, 0, 0)), (0.92, (24, 128, 98, 0, 0, 0)), (1.05, (-120, 40, 20, 0, 0, 0), "in"), (1.20, (-176, 20, -70, 0, 0, 0), "out"), (1.72, (-168, 30, -60, 0, 0, 0)), (2.10, (-70, 20, 10, 0, 0, 0)), (2.44, REST)],
       er=[(0, E0), (0.50, (-46, 6, 0)), (0.92, (-50, 8, 0)), (1.05, (40, -14, 0), "in"), (1.72, (30, -8, 0)), (2.44, E0)], shake=(1.12, 1.74, 0.8))

    # ฟ้าผ่ารอบตัว: ชูงวงล่อสายฟ้า ปีกกางเต็ม แล้วกระแทกทั้งตัวกับปลายปีกลงพื้น
    act("thunder", [
        K(0, base=stand),
        K(0.36, "io", body=(0, 0, -0.44), brot=(0, 8, 0), neck=(0, 14, 0), head=(0, 10, 0)),
        K(0.86, "out", body=(0, -0.24, 0.12), brot=(0, -17, 0), chest=(0, -8, 0), neck=(0, -13, 0), head=(0, -6, 0), jaw=(28,), L=(-0.12, 0.16, 0, 0), R=(0.12, -0.10, 0, 0)),
        K(1.26, "lin", body=(0, -0.26, 0.16), brot=(0, -19, 0), neck=(0, -16, 0), jaw=(34,)),
        K(1.34, "out", root=(0, 0, 0.34), brot=(0, -17, 0)),
        K(1.45, "in", root=(0, 0.10, 0), body=(0, 0.10, -0.78), brot=(0, 8, 0), chest=(0, 6, 0), neck=(0, 12, 0), head=(0, 2, 0), jaw=(10,), L=(-0.20, 0.16, 0, 0), R=(0.20, -0.10, 0, 0)),
        K(1.56, "out", body=(0, 0.10, -0.86), brot=(0, 10, 0), neck=(0, 15, 0)),
        K(1.96, "io", body=(0, 0.06, -0.70)),
        K(2.70, "io", base=stand),
    ], wings=[(0, MANT), (0.36, (4, 30, -40, -10, -30, 20, 10, 0)), (0.86, (2, -10, -2, 2, 10, 4, 0, -4), "out"), (1.26, (8, -12, 0, 4, 12, 4, 0, -4), "lin"), (1.34, (42, 2, 10, 10, 14, 6, 0, 0), "out"), (1.45, (-14, -4, -6, -6, 6, 0, 46, 0, -26), "in"), (1.60, (-16, 0, -6, -8, 8, 0, 50, 0, -30), "out"), (1.96, (-14, 4, -10, -8, 2, 4, 44, 0, -26)), (2.70, MANT)],
       trk=[(0, REST), (0.36, (10, 90, 60, 0, 0, 0)), (0.86, (-178, 14, -34, 0, 0, 0), "out"), (1.26, (-188, 10, -26, 0, 0, 0), "lin"), (1.45, (-66, -30, 30, 0, 0, 0), "in"), (1.60, (-56, -24, 58, 0, 0, 0), "out"), (1.96, (-54, -20, 54, 0, 0, 0)), (2.70, REST)],
       er=[(0, E0), (0.86, (36, -12, 0), "out"), (1.26, (42, -16, 0)), (1.46, (-36, 12, 0), "in"), (2.70, E0)], shake=(0.90, 1.34, 1.1), tr_lag=0.008)

    act("roar", [
        K(0, base=stand),
        K(0.30, "io", body=(0, -0.12, -0.34), brot=(0, 9, 0), neck=(0, 20, 0), head=(0, 16, 0), jaw=(0,)),
        K(0.50, "out", body=(0, 0.06, 0.04), brot=(0, -10, 0), chest=(0, -6, 0), neck=(0, -9, 0), head=(0, -7, 0), jaw=(38,), L=(-0.08, 0.18, 0, 0), R=(0.08, -0.10, 0, 0)),
        K(1.18, "lin", body=(0, 0.08, 0.02), brot=(0, -8, 0), neck=(0, -7, 0), head=(0, -5, 0), jaw=(36,)),
        K(1.70, "io", base=stand),
    ], wings=[(0, MANT), (0.30, FOLDW), (0.52, (38, -4, -4, 4, 8, 8, 0, 0), "out"), (1.18, (34, -6, -6, 2, 6, 8, 0, 0)), (1.70, MANT)],
       trk=[(0, REST), (0.30, (6, 80, 60, 0, 0, 0)), (0.52, UPS, "out"), (1.18, (-172, 48, -66, 0, 0, 0)), (1.70, REST)],
       er=[(0, E0), (0.30, (-44, 6, 0)), (0.52, (44, -14, 0), "out"), (1.18, (40, -10, 0)), (1.70, E0)], shake=(0.48, 1.22, 1.5))

    act("hit", [
        K(0, base=stand),
        K(0.09, "out", body=(-0.05, -0.16, -0.16), brot=(4, -4, -2), chest=(5, -4, -2), neck=(8, -8, -2), head=(5, -6, -3), jaw=(18,)),
        K(0.20, "io", body=(-0.03, -0.08, -0.16), neck=(4, 2, -1), head=(3, 6, -1), jaw=(8,)),
        K(0.40, "io", base=stand),
    ], wings=[(0, MANT), (0.09, (34, 12, -30, -4, -14, 12, 0, 0), "out"), (0.40, MANT)], trk=[(0, REST), (0.10, (-40, 20, -20, -20, -16, -10), "out"), (0.40, REST)], er=[(0, E0), (0.09, (16, -8, 0), "out"), (0.40, E0)], wave=(0, 0))

    # เสียหลัก: เข่าทรุด ปีกแผ่กับพื้น งวงหมดแรง แล้วค่อยยันลุก
    act("stagger", [
        K(0, base=stand),
        K(0.14, "out", body=(0, -0.24, 0.0), brot=(4, -10, 0), chest=(4, -6, 0), neck=(-10, -18, 0), head=(-10, -12, 6), jaw=(28,), R=(0.10, -0.24, 0, 0)),
        K(0.46, "in", body=(0.08, 0.10, -1.05), brot=(-4, 7, 4), chest=(-4, 4, 2), neck=(8, 22, 4), head=(8, -10, 8), jaw=(12,), L=(-0.12, 0.10, 0, 0)),
        K(0.58, "out", body=(0.09, 0.12, -1.14), brot=(-4, 9, 5), neck=(10, 27, 4), head=(8, -10, 8)),
        K(0.95, "io", body=(0.08, 0.10, -1.06), neck=(8, 23, 4), jaw=(16,)),
        K(1.35, "io", body=(0.09, 0.12, -1.12), neck=(10, 26, 4), jaw=(10,)),
        K(1.80, "io", body=(0, -0.04, -0.46), brot=(0, 7, 0), chest=(0, 4, 0), neck=(-8, 16, -3), head=(-10, 10, -6), jaw=(10,)),
        K(2.30, "io", base=stand),
    ], wings=[(0, MANT), (0.14, (40, 0, -10, 2, 0, 8, 0, 0), "out"), (0.48, (-4, 14, -14, -8, -4, 6, 60, 4, -38), "in"), (0.60, (-6, 16, -12, -10, -2, 4, 62, 6, -46), "out"), (1.35, (-6, 16, -14, -10, -4, 4, 62, 6, -45)), (1.80, (12, 20, -30, -8, -14, 12, 26, 0)), (2.30, MANT)],
       wr=[(0, MANT), (0.14, (40, 0, -10, 2, 0, 8, 0, 0), "out"), (0.48, (-4, 14, -14, -8, -4, 6, 60, 4, -26), "in"), (0.60, (-6, 16, -12, -10, -2, 4, 62, 6, -33), "out"), (1.35, (-6, 16, -14, -10, -4, 4, 62, 6, -32)), (1.80, (12, 20, -30, -8, -14, 12, 26, 0)), (2.30, MANT)],
       trk=[(0, REST), (0.14, (-60, -10, -30, 0, 0, 0), "out"), (0.52, (-66, -14, 40, -10, 24, 20), "in"), (0.95, (-62, -12, 44, -10, 26, 24)), (1.35, (-66, -14, 42, -10, 26, 24)), (1.80, (-30, 20, 20, 6, 6, 0)), (2.30, REST)],
       er=[(0, E0), (0.14, (10, -6, 0), "out"), (0.52, (-34, 18, 0), "in"), (1.35, (-36, 20, 0)), (1.80, (0, 4, 0)), (2.30, E0)], shake=(1.55, 1.95, 1.6))

    # ล้ม: ผงกร้องครั้งสุดท้าย แล้วทิ้งอกลงพื้น ปีกแผ่ราบ งวงทอดยาว
    act("death", [
        K(0, base=stand),
        K(0.24, "out", body=(0, -0.26, 0.10), brot=(0, -16, 0), chest=(0, -8, 0), neck=(-6, -14, 0), head=(-6, -8, 0), jaw=(38,), L=(-0.06, 0.20, 0, 0)),
        K(0.44, "io", body=(0, -0.14, -0.20), brot=(3, -10, 3), neck=(2, -10, 0), head=(0, -4, 0)),
        K(0.86, "in", body=(0.04, 0.30, -1.56), brot=(5, 16, 3), chest=(4, 10, 2), neck=(8, 18, 4), head=(6, -40, 8), jaw=(16,), L=(-0.34, 0.16, 0, 6), R=(0.34, -0.10, 0, 14)),
        K(0.98, "out", body=(0.04, 0.32, -1.63), brot=(5, 17, 3), neck=(9, 20, 4), head=(7, -42, 9)),
        K(1.12, "io", body=(0.04, 0.32, -1.60)),
        K(1.40, "io", body=(0.04, 0.32, -1.63), jaw=(12,)),
    ], wings=[(0, MANT), (0.24, (46, -4, 8, 10, 12, 8, 0, 0), "out"), (0.44, (42, 0, 4, 8, 10, 8, 10, 0)), (0.88, (2, 10, -4, -4, 0, 2, 74, 4, -24), "in"), (1.00, (0, 12, -6, -8, -2, 2, 76, 4, -37), "out"), (1.40, (0, 12, -6, -7, -2, 2, 76, 4, -36))],
       wr=[(0, MANT), (0.24, (46, -4, 8, 10, 12, 8, 0, 0), "out"), (0.44, (42, 0, 4, 8, 10, 8, 10, 0)), (0.88, (2, 16, -10, -6, -6, 4, 74, 4, -18), "in"), (1.00, (0, 20, -14, -10, -10, 6, 76, 4, -26), "out"), (1.40, (0, 20, -14, -9, -10, 6, 76, 4, -25))],
       trk=[(0, REST), (0.24, (-160, 30, -50, 0, 0, 0), "out"), (0.44, (-120, 0, -20, 0, 0, 0)), (0.90, (-44, -30, 26, 6, 20, 26), "in"), (1.04, (-40, -26, 34, 6, 22, 30), "out"), (1.40, (-40, -26, 34, 6, 22, 30))],
       er=[(0, E0), (0.24, (40, -12, 0), "out"), (0.90, (-20, 14, 0), "in"), (1.40, (-24, 20, 0))], life=((0, 1.0), (0.9, 0.3), (1.2, 0.0), (1.4, 0.0)))

    # ผุดจากเงา: ห่อปีกเหมือนดอกบัวตูม แล้วคลี่ทั้งลาน
    act("spawn", [
        K(0, base=stand, root=(0, 0, -5.70), body=(0, 0, -0.50), brot=(0, 10, 0), chest=(0, 8, 0), neck=(0, 24, 0), head=(0, 18, 0), jaw=(0,)),
        K(0.62, "out", root=(0, 0, 0.0), body=(0, 0, -0.42)),
        K(0.72, "io", body=(0, 0, -0.50), neck=(0, 28, 0)),
        K(0.84, "in", body=(0, 0, 0.04), brot=(0, -10, 0), chest=(0, -7, 0), neck=(0, -8, 0), head=(0, -5, 0), jaw=(32,), L=(-0.06, 0.10, 0, 0), R=(0.06, -0.10, 0, 0)),
        K(1.02, "out", body=(0, 0, 0.06), brot=(0, -11, 0), neck=(0, -10, 0)),
        K(1.50, "io", base=stand),
    ], wings=[(0, COCO), (0.72, (5, -102, -33, -12, -48, 0, 0, -52)), (0.86, (34, 0, 6, 6, 8, 6, 0, 0), "in"), (1.00, (44, 6, 10, 10, 12, 8, 4, 4), "out"), (1.50, MANT)],
       trk=[(0, (20, 120, 90, 0, 0, 0)), (0.72, (24, 128, 98, 0, 0, 0)), (0.88, (-130, 30, 10, 0, 0, 0), "in"), (1.04, (-160, 30, -60, 0, 0, 0), "out"), (1.50, REST)],
       er=[(0, (-50, 8, 0)), (0.72, (-50, 8, 0)), (0.88, (40, -12, 0), "in"), (1.50, E0)])


build()
