"""โคสิงห์เพลิงดำ (แรงค์ A) - กระทิงผสมสิงห์แห่งป่ากลับหัว หนอกสูงแบกแผงคอเป็นเปลวไฟดำขลิบทอง เขาซ้ายบิดเกลียวยาว เขาขวาหักและแผลถูกปิดด้วยทอง หนักจนพื้นยุบ"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

NAME = "kalalem"
# 0 หนังลำตัว 1 เปลวดำ 2 หนังเข้ม 3 เขา/กีบ 4 เขี้ยว 5 หนังหน้า 6 แผ่นเขาหน้าผาก 20 แล็กเกอร์ดำ 21 ทอง 24 เรืองทอง
PAL = {0: "#483f5a", 1: "#32263f", 2: "#332a42", 3: "#8d7f70", 4: "#e2d6bb", 5: "#5f5664", 6: "#7d7274", 20: "#3b3246", 21: "#b8a670", 24: "#ffd86b"}

BONES = {
    "root": (None, (0, 0, 0), (0, 0.15, 0)),
    "hips": ("root", (0, 0.74, 1.12), (0, 0.42, 1.18)),
    "spine": ("hips", (0, 0.42, 1.18), (0, 0.02, 1.24)),
    "chest": ("spine", (0, 0.02, 1.24), (0, -0.60, 1.32)),
    "neck": ("chest", (0, -0.60, 1.34), (0, -0.98, 1.32)),
    "head": ("neck", (0, -0.98, 1.32), (0, -1.60, 1.27)),
    "jaw": ("head", (0, -1.10, 1.20), (0, -1.52, 1.10)),
}
TAILP = [(0, 0.98, 1.24), (0, 1.14, 1.20), (0, 1.29, 1.03), (0, 1.40, 0.86), (0, 1.54, 0.78), (0, 1.70, 0.86)]
for i_ in range(5):
    BONES[f"tail{i_ + 1}"] = ("hips" if i_ == 0 else f"tail{i_}", TAILP[i_], TAILP[i_ + 1])
TAIL = [f"tail{i_ + 1}" for i_ in range(5)]
for s_, x_ in ((".L", 1), (".R", -1)):
    BONES["fleg1" + s_] = ("chest", (0.35 * x_, -0.46, 1.10), (0.44 * x_, -0.27, 0.70))
    BONES["fleg2" + s_] = ("fleg1" + s_, (0.44 * x_, -0.27, 0.70), (0.44 * x_, -0.40, 0.25))
    BONES["fleg3" + s_] = ("fleg2" + s_, (0.44 * x_, -0.40, 0.25), (0.45 * x_, -0.56, 0.0))
    BONES["bleg1" + s_] = ("hips", (0.23 * x_, 0.74, 1.02), (0.32 * x_, 0.50, 0.66))
    BONES["bleg2" + s_] = ("bleg1" + s_, (0.32 * x_, 0.50, 0.66), (0.31 * x_, 0.88, 0.36))
    BONES["bleg3" + s_] = ("bleg2" + s_, (0.31 * x_, 0.88, 0.36), (0.31 * x_, 0.76, 0.0))
# กระดูกเปลวไฟ: วงหน้า (คอ) วงหลัง (อก) และสันหลัง
BONES["m1T"] = ("neck", (0, -0.86, 1.50), (0, -0.70, 1.95))
BONES["m2T"] = ("chest", (0, -0.52, 1.66), (0, -0.25, 2.15))
BONES["mB"] = ("spine", (0, 0.10, 1.52), (0, 0.40, 1.80))
for s_, x_ in ((".L", 1), (".R", -1)):
    BONES["m1" + s_] = ("neck", (0.16 * x_, -0.86, 1.32), (0.55 * x_, -0.66, 1.42))
    BONES["m2" + s_] = ("chest", (0.24 * x_, -0.56, 1.34), (0.72 * x_, -0.24, 1.55))
MANE = ["m1T", "m2T", "mB", "m1.L", "m1.R", "m2.L", "m2.R"]
H = {n: b[1] for n, b in BONES.items()}
T = {n: b[2] for n, b in BONES.items()}
F = np.float32


# ---------------------------------------------------------------- ตัวช่วยเฉพาะไฟล์นี้
def flame(pts, w, side, base, tip, n=5, th=0.16, rim=0.20, amp=0.9, dark=1, lit=24, prof=(0.60, 1.0, 0.84, 0.44, 0.17, 0.0), flip=False):
    """ลิ้นไฟแบนปลายแหลม ขอบนอกข้างหนึ่งเรืองทอง  side = ทิศความกว้าง  น้ำหนักไล่จากกระดูก base ไป tip"""
    P = S.catmull(pts, n)
    Tn = S.norm(np.gradient(P, axis=0))
    t = np.linspace(0, 1, n)
    q = np.interp(t, np.linspace(0, 1, len(prof)), prof)
    s0 = S.v3(side) * (-1 if flip else 1)
    V, C = [], []
    for i in range(n):
        s = S.norm(s0 - Tn[i] * float(s0 @ Tn[i]))
        u = np.cross(Tn[i], s)
        h = w * q[i] * 0.5
        d = th * w * (0.3 + 0.7 * q[i]) * 0.5 if q[i] > 0 else 0
        r = min(rim * w * 0.5 * (0.7 + 0.3 * q[i]), h * 0.8)
        V += [P[i] - s * h, P[i] - s * (h - r) + u * d, P[i] + s * h, P[i] - s * (h - r) - u * d]
        a, b = 0.55 + 0.45 * t[i], 0.45 + 0.55 * min(1, t[i] * 1.6)
        C += [(b,) * 3, (a,) * 3, (a,) * 3, (a,) * 3]
    faces, fs = [], []
    for r in range(n - 1):
        for i, sl in enumerate((lit, dark, dark, lit)):
            j = (i + 1) % 4
            if q[r + 1] <= 0:
                faces.append((r * 4 + j, r * 4 + i, (r + 1) * 4))
            else:
                faces.append((r * 4 + j, r * 4 + i, (r + 1) * 4 + i, (r + 1) * 4 + j))
            fs.append(sl)
    k = np.repeat(np.clip(t * 1.15, 0, 1) ** 1.2 * amp, 4).astype(F)
    ww = {base: 1 - k}
    ww[tip] = ww.get(tip, 0) + k
    ch = S.Chunk(np.asarray(V, F), faces, dark, None, 30, color=np.asarray(C, F), weights=ww, fslot=fs)
    return _tip_weld(ch)


def lick(p, d, b, L, curl=1.0, wig=None, k=1.0):
    """เส้นแกนลิ้นไฟ: พุ่งตาม d แล้วสะบัดไปทาง b ปลายงุ้มกลับ  wig = ทิศส่ายข้างเป็นตัว S"""
    p, d, b = S.v3(p), S.v3(d), S.v3(b)
    w = S.v3(wig) * L * k if wig is not None else S.v3((0, 0, 0))
    return [p, p + d * L * 0.34 + b * L * 0.02 + w * 0.07, p + d * L * 0.58 + b * L * 0.20 * curl + w * 0.09, p + d * L * 0.68 + b * L * 0.50 * curl - w * 0.03, p + d * L * 0.60 + b * L * 0.92 * curl - w * 0.20]


def _tip_weld(ch):
    """ทิ้งจุดซ้ำที่ปลาย (จุดที่ไม่มีหน้าใช้)"""
    used = sorted({i for f in ch.f for i in f})
    mp = {o: k for k, o in enumerate(used)}
    ch.f = [tuple(mp[i] for i in f) for f in ch.f]
    ch.v, ch.c = ch.v[used], ch.c[used]
    if ch.w:
        ch.w = {b: a[used] for b, a in ch.w.items()}
    return ch


def horn(pts, radii, slot, turns=2.0, seg=8, n=14, flat=0.62, end=None, ridge=0.0):
    """เขาบิดเกลียว: หน้าตัดรีหมุนไปตามความยาว  end = ช่องสีปิดปลายตัด"""
    P = S.catmull(pts, n)
    Tn = S.norm(np.gradient(P, axis=0))
    rr = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
    x = S.norm(np.cross((0, 0, 1.0), Tn[0]))
    V, faces, C = [], [], []
    for i in range(n):
        x = S.norm(x - Tn[i] * float(x @ Tn[i]))
        y = np.cross(Tn[i], x)
        a0 = 2 * math.pi * turns * i / (n - 1)
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ex, ey = math.cos(a), math.sin(a) * flat
            ca, sa = math.cos(a0), math.sin(a0)
            V.append(P[i] + (x * (ex * ca - ey * sa) + y * (ex * sa + ey * ca)) * rr[i])
            C.append((0.55 + 0.45 * i / (n - 1),) * 3)
    for r in range(n - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((r * seg + k, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + k))
    faces.append(tuple(range(seg - 1, -1, -1)))
    faces.append(tuple((n - 1) * seg + k for k in range(seg)))
    fs = [slot] * (len(faces) - 1) + [end if end is not None else slot]
    return S.Chunk(np.asarray(V, F), faces, slot, None, 32, color=np.asarray(C, F), fslot=fs)


def ring(cy, cz, rx, rz, a):
    """จุดบนวงแผงคอ a = องศา (0 = ซ้าย, 90 = บน)"""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([rx * c, cy, cz + rz * s]), np.array([c, 0, s]), np.array([-s, 0, c])


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.62, ao_scale=1.8)
    # ---------------- ลำตัว: น้ำหนักทั้งหมดอยู่ข้างหน้า หนอกสูง ท้ายสอบ
    b = S.Sculpt(0, voxel=0.024, adapt=0.35, wsoft=0.055)
    b.add(S.ell((0, -0.30, 1.12), (0.49, 0.62, 0.49), (4, 0, 0)), 0.10, "chest")
    b.add(S.ell((0, -0.32, 1.52), (0.215, 0.56, 0.35), (-7, 0, 0)), 0.16, "chest")             # หนอก
    b.add(S.ell((0, 0.24, 1.09), (0.375, 0.52, 0.375)), 0.16, "spine")
    b.add(S.ell((0, 0.70, 1.06), (0.31, 0.37, 0.32), (-10, 0, 0)), 0.12, "hips")
    b.add(S.ell((0.15, 0.80, 1.14), (0.15, 0.21, 0.18)), 0.08, "hips", mir=True)
    b.add(S.cone((0, -0.52, 1.36), (0, -1.00, 1.33), 0.36, 0.24), 0.12, "neck")
    b.add(S.ell((0, -0.80, 1.08), (0.11, 0.30, 0.22), (-18, 0, 0)), 0.10, "neck")                # เหนียงคอ
    b.add(S.ell((0.385, -0.43, 1.19), (0.205, 0.30, 0.43), (12, 8, 0)), 0.05, "fleg1.L", mir=True)  # หัวไหล่ก้อนใหญ่
    b.add(S.ell((0.44, -0.26, 0.96), (0.125, 0.16, 0.26), (-14, 0, 0)), 0.05, "fleg1.L", mir=True)
    b.add(S.cone(H["fleg1.L"], H["fleg2.L"], 0.20, 0.155), 0.07, "fleg1.L", mir=True)
    b.add(S.cone(H["fleg2.L"], (0.445, -0.35, 0.48), 0.158, 0.158), 0.03, "fleg2.L", mir=True)
    b.add(S.cone((0.445, -0.35, 0.48), H["fleg3.L"], 0.155, 0.118), 0.03, "fleg2.L", mir=True)
    b.add(S.cone(H["fleg3.L"], (0.45, -0.46, 0.12), 0.125, 0.155), 0.03, "fleg3.L", mir=True)
    b.add(S.ell((0.27, 0.62, 0.88), (0.165, 0.29, 0.34), (24, 0, 0)), 0.06, "bleg1.L", mir=True)
    b.add(S.cone(H["bleg1.L"], H["bleg2.L"], 0.19, 0.125), 0.06, "bleg1.L", mir=True)
    b.add(S.cone(H["bleg2.L"], H["bleg3.L"], 0.125, 0.082), 0.025, "bleg2.L", mir=True)
    b.add(S.cone(H["bleg3.L"], (0.31, 0.80, 0.10), 0.086, 0.110), 0.02, "bleg3.L", mir=True)
    b.tube(TAILP[:5], [0.095, 0.060, 0.046, 0.040, 0.038], TAIL[:4], k=0.03, n=12)
    m.sculpt(b, tris=1800)
    # ---------------- กีบเล็บ: หน้าเป็นกีบแยกกึ่งเล็บสิงห์ หลังเป็นกีบ
    for (x, y, bn, k) in ((0.45, -0.52, "fleg3", 1.28), (0.31, 0.755, "bleg3", 0.92)):
        for sg in (-1, 1):
            hoof = [(0.0, -0.165 * k), (0.052 * k, -0.150 * k), (0.082 * k, -0.02), (0.075 * k, 0.095 * k), (0.004, 0.10 * k)]
            o = [(px * sg, py) for px, py in hoof]
            c = S.slab(o, 0.125 * k, 3, "xy", 0.022 * k, (0, 0, 0), edge=3)
            top = c.v[:, 2] > 0.01
            c.v[top, 1] = c.v[top, 1] * 0.72 + 0.045 * k                    # ลาดหน้ากีบ
            c.v[top, 0] *= 0.80
            c.v[:, 2] += 0.0625 * k
            c.c = np.repeat((0.70 + 0.30 * (c.v[:, 2:3] < 0.05)).astype(F), 3, 1)
            m.add(c.xform(S.rot_xyz((0, 0, -10 * sg)), (x + 0.026 * k * sg, y, 0)), bone=bn + ".L", mir=True)
        m.add(S.bbox((x, y - 0.02 * k, 0.040 * k), (0.030 * k, 0.085 * k, 0.038 * k), 24, taper=0.7), bone=bn + ".L", mir=True)
    # แผ่นเขาหุ้มข้อเท้าหน้า
    m.add(S.slab([(0, 0.17), (0.085, 0.10), (0.095, -0.03), (0, -0.15), (-0.095, -0.03), (-0.085, 0.10)], 0.055, 6, "xz", 0.026, (0, 0, 0), edge=3).xform(S.rot_xyz((14, 0, 4)), (0.448, -0.505, 0.36)), bone="fleg2.L", mir=True)
    # ---------------- หัว: หน้าผากโหนกแบบกระทิง ปากกว้างแบบสิงห์
    he = S.Sculpt(5, voxel=0.0175, adapt=0.3, wsoft=0.03)
    he.add(S.ell((0, -1.12, 1.35), (0.205, 0.22, 0.185)), 0.04, "head")
    he.add(S.ell((0, -1.13, 1.49), (0.165, 0.15, 0.085), (14, 0, 0)), 0.05, "head")
    he.add(S.cone((0, -1.20, 1.33), (0, -1.50, 1.255), 0.165, 0.125), 0.05, "head")
    he.add(S.box((0, -1.53, 1.255), (0.125, 0.085, 0.075), 0.05, (6, 0, 0)), 0.05, "head")
    he.add(S.ell((0, -1.615, 1.300), (0.092, 0.045, 0.050)), 0.02, "head")
    he.add(S.ell((0.078, -1.575, 1.215), (0.062, 0.068, 0.052)), 0.02, "head", mir=True)
    he.add(S.ell((0.120, -1.27, 1.432), (0.085, 0.125, 0.036), (16, 8, 24)), 0.02, "head", mir=True)    # สันคิ้วดุ
    he.add(S.ell((0.150, -1.24, 1.275), (0.066, 0.150, 0.066), (8, 0, 10)), 0.03, "head", mir=True)
    he.cut(S.ell((0.148, -1.375, 1.372), (0.060, 0.085, 0.034), (18, 0, 26)), 0.012, mir=True)
    he.cut(S.ell((0.050, -1.652, 1.302), (0.026, 0.026, 0.017), (0, 0, 24)), 0.008, mir=True)
    he.cut(S.box((0, -1.50, 1.165), (0.115, 0.17, 0.032), 0.015, (4, 0, 0)), 0.012)
    m.sculpt(he, tris=600, field=True)
    j = S.Sculpt(2, voxel=0.0175, adapt=0.3)
    j.add(S.cone((0, -1.10, 1.185), (0, -1.50, 1.115), 0.095, 0.070), 0.03, "jaw")
    j.add(S.ell((0.080, -1.14, 1.185), (0.060, 0.12, 0.070)), 0.03, "jaw", mir=True)
    j.add(S.ell((0, -1.54, 1.110), (0.090, 0.060, 0.045)), 0.03, "jaw")
    m.sculpt(j, tris=170, field=False)
    # หน้ากากเขากลางหน้าผาก มีรอยร้าวทอง
    m.add(S.slab([(0, 0.17), (0.085, 0.12), (0.105, 0.02), (0.060, -0.10), (0, -0.26), (-0.060, -0.10), (-0.105, 0.02), (-0.085, 0.12)], 0.050, 6, "xz", 0.022, (0, 0, 0), edge=6).xform(S.rot_xyz((-66, 0, 0)), (0, -1.285, 1.475)), bone="head")
    crack = [(0.004, 0.155), (0.026, 0.09), (0.004, 0.045), (0.034, -0.01), (-0.004, -0.07), (0.008, -0.20), (-0.016, -0.07), (0.014, -0.01), (-0.014, 0.045), (0.010, 0.09)]
    m.add(S.slab(crack, 0.012, 21, "xz", 0, (0, 0, 0)).xform(S.rot_xyz((-66, 0, 0)), (0, -1.300, 1.494)), bone="head")
    # ตาเรือง: เสี้ยวคมลากหางตา
    eye = [(-0.062, 0.004), (-0.020, 0.024), (0.040, 0.020), (0.085, 0.046), (0.046, -0.004), (0.000, -0.018)]
    m.add(S.slab(eye, 0.020, 24, "yz", 0, (0, 0, 0)).xform(S.rot_xyz((14, 0, -24)), (0.137, -1.372, 1.376)), bone="head", mir=True)
    for sx in (-1, 1):                                                                          # เขี้ยวบนล่าง
        m.add(S.lathe([(0.021, 0), (0.017, -0.05), (0.0, -0.115)], 4, 6, (0.088 * sx, -1.560, 1.205), axis=(-0.10 * sx, 0.10, 1)), bone="head")
        m.add(S.lathe([(0.024, 0), (0.020, 0.07), (0.0, 0.17)], 4, 6, (0.112 * sx, -1.515, 1.118), axis=(0.22 * sx, -0.10, 1)), bone="jaw")
        o = [(0, -0.030), (0.10, -0.045), (0.150, -0.012), (0.205, -0.004), (0.10, 0.034), (0, 0.030)]   # หูขาดลู่หลัง
        m.add(S.slab([(p[0] * sx, p[1]) for p in o], 0.028, 0, "xz", 0.010, (0, 0, 0), edge=2).xform(S.rot_xyz((-20, 6 * sx, 38 * sx)), (0.165 * sx, -1.03, 1.385)), bone="head")
    # ---------------- เขาบิด ซ้ายสมบูรณ์ ขวาหักปิดแผลด้วยทอง
    hp = [(0.10, -1.08, 1.470), (0.34, -1.02, 1.555), (0.66, -0.98, 1.640), (0.92, -1.02, 1.820), (0.97, -1.16, 2.080), (0.84, -1.30, 2.320)]
    m.add(horn(hp, (0.128, 0.120, 0.102, 0.078, 0.046, 0.004), 3, turns=2.1, n=17), bone="head")
    br = S.catmull(hp, 40)[:19]
    m.add(horn([(-p[0], p[1], p[2]) for p in br[::6]], (0.128, 0.120, 0.108, 0.100), 3, turns=-0.95, n=8, end=21), bone="head")
    e, d = br[-1] * S.v3((-1, 1, 1)), S.norm((br[-1] - br[-3]) * S.v3((-1, 1, 1)))
    m.add(S.lathe([(0.094, -0.075), (0.104, -0.055), (0.100, 0.0), (0.050, 0.030)], 21, 8, tuple(e), axis=tuple(d), notch=lambda a: 1 + 0.06 * math.sin(3 * a)), bone="head")
    for i, (a, l) in enumerate(((0.4, 0.13), (2.4, 0.09), (4.4, 0.06))):                        # เศษเขาแหลมที่เหลือ
        R = S.basis_from_dir(d)
        o = R @ S.v3((math.cos(a) * 0.045, math.sin(a) * 0.045, 0.0))
        m.add(S.lathe([(0.042, 0), (0.0, l)], 3 if i else 21, 5, tuple(e + o), axis=tuple(d + 0.25 * o)), bone="head")
    # ---------------- แผงคอเปลวไฟดำขลิบทอง
    mb = S.Sculpt(1, voxel=0.03, adapt=0.4)                                                      # มวลแผงคอ ให้ลิ้นไฟงอกออกมา
    mb.add(S.ell((0, -0.74, 1.35), (0.375, 0.20, 0.375), (-12, 0, 0)), 0.03, "chest")
    mb.add(S.ell((0, -0.93, 1.35), (0.285, 0.14, 0.290), (-8, 0, 0)), 0.06, "neck")
    mb.add(S.ell((0, -0.42, 1.60), (0.255, 0.40, 0.29), (-10, 0, 0)), 0.08, "chest")
    m.sculpt(mb, tris=210, field=False)
    rnd = np.random.RandomState(11)
    side_bone = lambda a, r: r + ("T" if 48 < a < 132 else (".L" if a <= 48 or a > 270 else ".R"))
    Z = np.array([0, 0, 1.0])
    for i, a in enumerate((-50, -20, 8, 36, 63, 90, 117, 144, 172, 200, 230)):                    # วงหน้า ล้อมใบหน้า
        p, d_, tg = ring(-0.95, 1.34, 0.20, 0.215, a)
        L = (0.44, 0.58)[i % 2] + 0.10 * abs(math.cos(math.radians(a))) + 0.06 * (a == 90)
        sg = 1 if a > 90 else -1
        m.add(flame(lick(p, d_, S.norm(Z * 0.62 + np.array([0, 0.80, 0])), L, 0.8, tg, sg * (1, -0.8)[i % 2]), (0.20, 0.25)[i % 2], tg, "neck", side_bone(a, "m1"), n=(5, 6)[i % 2], amp=0.75 + 0.2 * rnd.rand(), flip=a > 90))
    for i, a in enumerate((-24, 5, 32, 57, 80, 103, 127, 152, 178, 204)):                        # วงหลัง ยาวกว่า พุ่งไปข้างหลัง
        p, d_, tg = ring(-0.68, 1.36, 0.29, 0.29, a)
        L = (0.70, 0.92)[i % 2] + 0.08 * math.sin(math.radians(max(0, min(180, a)))) + 0.10 * abs(math.cos(math.radians(a)))
        sg = 1 if a > 90 else -1
        m.add(flame(lick(p, d_, S.norm(Z * 0.55 + np.array([0, 0.90, 0])), L, 1.0, tg, sg * (1, -1)[i % 2]), (0.26, 0.34)[i % 2], tg, "chest", side_bone(a, "m2"), n=6, amp=0.75 + 0.2 * rnd.rand(), flip=a > 90))
    for i in range(7):                                                                           # ครีบไฟตามสันหลัง เอียงสลับซ้ายขวาให้เห็นจากด้านหลัง
        t = i / 6
        y, z = -0.36 + 1.20 * t, 1.80 - 0.50 * t ** 0.9 + 0.03 * math.sin(3 * t)
        L = 0.66 * (1 - 0.46 * t) * (1.15 if i % 2 == 0 else 0.82)
        x = 0.06 * (1 if i % 2 else -1)
        m.add(flame(lick((x, y, z - 0.08), S.norm((x * 3, 0.25, 1)), S.norm((x * 1.5, 1, 0.32)), L, 0.9, (1, 0, 0), -math.copysign(0.9, x)), 0.34 * (1 - 0.36 * t) * (1.1 if i % 2 == 0 else 0.9), (math.copysign(0.75, x), -1, 0.3),
                    "chest" if y < -0.05 else ("spine" if y < 0.45 else "hips"), "m2T" if y < -0.05 else "mB", amp=0.8 if y < 0.5 else 0.45, th=0.18, flip=False))
    for x, L in ((0.0, 0.40), (0.12, 0.30), (-0.12, 0.30)):                                       # เคราใต้คาง
        m.add(flame(lick((x, -1.00, 1.12), S.norm((x, -0.1, -1)), S.norm((x, 0.9, -0.3)), L, 0.8, (1, 0, 0), 0.8 if x > 0 else -0.8), 0.15, (1, 0, 0), "neck", "m1.L" if x > 0 else "m1.R", amp=0.35))
    for i, (z, L) in enumerate(((0.70, 0.42), (0.52, 0.36), (0.36, 0.28))):                       # ไฟหลังแขน
        y = -0.16 - 0.09 * i
        m.add(flame(lick((0.45, y, z), S.norm((0.22, 1, -0.05)), S.norm((0.1, 0.35, 1)), L, 0.9), 0.18 - 0.02 * i, (0, 0.2, 1), "fleg2.L", "fleg2.L", n=4), mir=True)
    for i, (x, y, z, L) in enumerate(((0.36, 0.86, 1.02, 0.42), (0.40, 0.90, 0.80, 0.36))):        # ไฟหลังสะโพก
        m.add(flame(lick((x - 0.06, y - 0.05, z), S.norm((0.55, 1, 0.1)), S.norm((0.1, 0.45, 1)), L, 0.9), 0.20 - 0.02 * i, (0.3, 0.2, 1), "bleg1.L", "bleg1.L", n=5), mir=True)
    # พู่หางเป็นคบไฟ ลิ้นไฟรวบขึ้นข้างบน
    e = S.v3(TAILP[4])
    for i in range(6):
        a = i * math.pi / 3 + 0.3
        c, s_ = math.cos(a), math.sin(a)
        L = (0.74, 0.52)[i % 2]
        m.add(flame(lick(e + (c * 0.03, -0.08, s_ * 0.03), S.norm((c * 0.42, 1.0, s_ * 0.42 + 0.05)), S.norm((-c * 0.18, 0.30, 1.0)), L, 0.9, (-s_, 0, c), 0.8), 0.17, (-s_, 0, c), "tail4", "tail5", amp=1.0))
    ob = m.build(rig)

    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=2.1, radius=0.85, eye=1.45, walkSpeed=3.03, attacks=dict(
        attack1=dict(dur=1.60, hit=[0.77], shape="arc", range=3.0, arc=140, lunge=0.4),
        attack2=dict(dur=2.20, hit=[0.90], shape="charge", range=9.0, width=1.9, time=0.62),
        attack3=dict(dur=1.95, hit=[1.01], shape="circle", range=4.2))))
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


def burn(ph, gain=1.0, sweep=0.0):
    """เปลวไฟไหว  ph = รอบ (วนครบทุก 1)  sweep+ = ลู่ไปข้างหลังตามแรงลม  sweep- = พองชัน"""
    o = {}
    for i, b in enumerate(MANE):
        a = 2 * math.pi * (ph + i * 0.37)
        s, c = gain * math.sin(a), gain * (0.6 * math.sin(a + 1.9) + 0.4 * math.sin(2 * a + i))
        if b.endswith(".L"):
            o["@" + b] = (5 * s + sweep, 3 * c, 5 * c)
        elif b.endswith(".R"):
            o["@" + b] = (5 * s - sweep, 3 * c, -5 * c)
        else:
            o["@" + b] = (4 * c, 5 * s - sweep, 5 * c)
    return o


def animate(rig):
    r = A.Beast(rig, ["hips", "spine", "chest"], {"FL": ("fleg1.L", "fleg2.L", "fleg3.L"), "FR": ("fleg1.R", "fleg2.R", "fleg3.R"), "BL": ("bleg1.L", "bleg2.L", "bleg3.L"), "BR": ("bleg1.R", "bleg2.R", "bleg3.R")},
                neck=["neck", "head"], jaw="jaw", tail=TAIL)
    K = A.K
    Z4 = dict(FL=(0, 0, 0, 0), FR=(0, 0, 0, 0), BL=(0, 0, 0, 0), BR=(0, 0, 0, 0))
    stand = dict(root=(0, 0, 0), rrot=(0, 0, 0), body=(0, 0, -0.05), brot=(0, 0, 0), chest=(0, 3, 0), neck=(0, 8, 0), head=(0, 12, 0), jaw=(5,), tail=(0, 14), **Z4)

    def clip(name, keys, sweep=((0, 0.0), (1, 0.0)), hz=1.7, wag=10, extra=None):
        dur = keys[-1][0]
        sw = A.keyed(*sweep)

        def over(p, c):
            c["fk"] = burn(p * dur * hz, 1.0, sw(p * dur))
            c["wave"] = (wag, 5, (p * dur * 0.9) % 1)
            return extra(p * dur, c) if extra else c
        return r.clip(name, keys, over=over)

    r.breathe("idle", 2.2, stand, amp=0.022, wave=(12, 6), look=6, jaw=6, fk=lambda p: burn(p * 3, 1.0))
    # เดินเหยาะหนัก: ตัวกระแทกลงทุกก้าว หัวโยกสวน
    r.gait("move", 0.76, {"FL": 0.0, "BR": 0.07, "FR": 0.50, "BL": 0.57}, stride=1.06, lift=0.24, duty=0.46, base={**stand, "neck": (0, 16, 0), "head": (0, 8, 0), "body": (0, 0, -0.08), "tail": (0, 30)}, bob=0.045, pitch=3.5, sway=4, nod=5, wave=(10, 7), jaw=8, toe=40, fk=lambda p: burn(p * 2, 1.1, 12))
    # ขวิด: ก้มบิดไปขวา ค้าง -> เสยขึ้นซ้ายด้วยเขาเกลียว -> ลอยค้าง -> ทิ้งน้ำหนักลง
    clip("attack1", [
        K(0, base=stand),
        K(0.34, "io", body=(0.05, -0.16, -0.14), brot=(-9, 5, 2), chest=(-14, 10, -6), neck=(-20, 21, -10), head=(-16, 17, -14), jaw=(1,), tail=(-20, 50), FL=(0.02, 0.06, 0, 0)),
        K(0.64, "out", body=(0.08, -0.22, -0.19), brot=(-12, 7, 3), chest=(-18, 13, -8), neck=(-27, 24, -14), head=(-20, 19, -18)),
        K(0.76, "in", root=(0, 0.34, 0), body=(-0.05, 0.16, 0.04), brot=(12, -8, 5), chest=(18, -5, 8), neck=(24, -2, 16), head=(22, 6, 20), jaw=(20,), tail=(30, -10), FL=(0, 0.10, 0.20, 30), FR=(0, 0.0, 0.02, 10)),
        K(0.86, "out", root=(0, 0.42, 0), brot=(17, -14, 7), chest=(24, -13, 10), neck=(33, -16, 18), head=(28, -10, 22), FL=(-0.02, 0.18, 0.34, 40), FR=(0, 0.02, 0.10, 20)),
        K(1.04, "in", root=(0, 0.36, 0), body=(-0.02, 0.10, -0.14), brot=(6, 5, 2), chest=(10, 8, 2), neck=(16, 14, 4), head=(12, 10, 4), jaw=(12,), FL=(0, 0.10, 0, 0), FR=(0, 0, 0, 0)),
        K(1.16, "out", body=(-0.02, 0.10, -0.17)),
        K(1.60, "io", base=stand),
    ], sweep=((0, 0.0), (0.6, -8.0), (0.76, 26.0, "in"), (1.1, 6.0), (1.6, 0.0)))

    # พุ่งชน: ตะกุยดินสองที -> ก้มเขา -> ควบเต็มแรง -> ไถลเบรก
    def run(t, c):
        w = min(max((t - 0.84) / 0.08, 0), 1) * min(max((1.56 - t) / 0.06, 0), 1)
        if w > 0:
            q = (t - 0.84) / 0.34
            for k, ph in (("BL", 0.0), ("BR", 0.12), ("FL", 0.50), ("FR", 0.62)):
                st = A.step((q + ph) % 1, 1.35, 0.30, 0.38, 45)
                c[k] = tuple(np.asarray(c[k]) * (1 - w) + np.asarray(st) * w)
            a = 2 * math.pi * q
            c["body"] = tuple(np.asarray(c["body"]) + (0, 0, w * 0.06 * math.sin(a)))
            c["brot"] = tuple(np.asarray(c["brot"]) + (0, w * 6 * math.sin(a + 0.6), 0))
            c["chest"] = tuple(np.asarray(c["chest"]) + (0, w * 9 * math.sin(a), 0))
            c["neck"] = tuple(np.asarray(c["neck"]) - (0, w * 9 * math.sin(a), 0))
        return c
    clip("attack2", [
        K(0, base=stand),
        K(0.18, "io", body=(0.03, -0.08, -0.08), neck=(0, 22, 0), head=(0, 24, 0), FR=(0, 0.24, 0.18, -10), tail=(0, 60)),
        K(0.34, "in", body=(0.03, -0.12, -0.12), neck=(4, 28, 0), head=(0, 28, 0), FR=(0, -0.24, 0.0, 30), jaw=(14,)),
        K(0.48, "io", body=(0.03, -0.12, -0.12), FR=(0, 0.26, 0.20, -10), jaw=(2,)),
        K(0.62, "in", body=(0.02, -0.18, -0.18), brot=(0, 4, 0), neck=(0, 32, 0), head=(0, 32, 0), FR=(0, -0.26, 0.0, 30), jaw=(16,)),
        K(0.84, "out", body=(0, -0.26, -0.22), brot=(0, 6, 0), chest=(0, 8, 0), neck=(0, 31, 0), head=(0, 29, 0), FR=(0, 0, 0, 0), jaw=(0,)),
        K(0.96, "in", root=(0, 0.40, 0), body=(0, 0.10, -0.08), brot=(0, 2, 0), chest=(0, 2, 0), neck=(0, 30, 0), head=(0, 26, 0), jaw=(10,), tail=(0, 20)),
        K(1.50, "lin", root=(0, 0.50, 0)),
        K(1.62, "out", root=(0, 0.56, 0), body=(0, -0.10, -0.18), brot=(0, -10, 0), chest=(0, -6, 0), neck=(0, -14, 0), head=(0, -10, 0), jaw=(34,), FL=(0, 0.34, 0, -8), FR=(0, 0.26, 0, -8), BL=(0, 0.20, 0, 10), BR=(0, 0.14, 0, 10), tail=(0, -20)),
        K(1.82, "io", root=(0, 0.44, 0), body=(0, 0.0, -0.10), brot=(0, 4, 0), neck=(0, 18, 0), head=(0, 6, 0)),
        K(2.20, "io", base=stand),
    ], sweep=((0, 0.0), (0.8, -12.0), (0.98, 34.0, "in"), (1.5, 30.0), (1.66, -18.0), (2.2, 0.0)), hz=2.2, extra=run)
    # กระทืบไฟ: ยันตัวขึ้นสองขาหลัง ค้าง -> ทิ้งทั้งตัวลงสองกีบหน้า
    clip("attack3", [
        K(0, base=stand),
        K(0.26, "io", body=(0, -0.10, -0.18), brot=(0, 5, 0), chest=(0, 8, 0), neck=(0, 26, 0), head=(0, 22, 0), tail=(0, 60)),
        K(0.66, "out", body=(0, -0.20, 0.02), brot=(0, -36, 0), chest=(0, -16, 0), neck=(0, -4, 0), head=(0, 14, 0), jaw=(20,), FL=(0.02, 0.22, 1.12, 62), FR=(-0.02, 0.34, 0.92, 48), BL=(0, 0.04, 0, 0), BR=(0, 0.04, 0, 0), tail=(0, -10)),
        K(0.90, "lin", body=(0, -0.22, 0.04), brot=(0, -41, 0), neck=(0, -10, 0), head=(0, 4, 0), jaw=(34,), FL=(0.02, 0.24, 1.24, 70), FR=(-0.02, 0.32, 1.06, 60)),
        K(1.01, "in3", root=(0, 0.10, 0), body=(0, 0.06, -0.18), brot=(0, 8, 0), chest=(0, 6, 0), neck=(0, 17, 0), head=(0, -4, 0), jaw=(36,), FL=(0.05, 0.10, 0, 0), FR=(-0.05, 0.12, 0, 0)),
        K(1.12, "out", body=(0, 0.06, -0.24), brot=(0, 9, 0), neck=(0, 19, 0), head=(0, -8, 0), tail=(0, 70)),
        K(1.40, "io", body=(0, 0.04, -0.20), brot=(0, 6, 0), jaw=(24,)),
        K(1.95, "io", base=stand),
    ], sweep=((0, 0.0), (0.66, 14.0), (0.9, 22.0), (1.02, -34.0, "in"), (1.4, -16.0), (1.95, 0.0)), hz=2.2)
    clip("hit", [K(0, base=stand), K(0.08, "out", root=(0, -0.10, 0), body=(0.05, -0.06, -0.06), brot=(-5, -5, 5), chest=(-12, -6, 0), neck=(-20, -14, -8), head=(-14, -12, -12), jaw=(28,), tail=(30, -20)),
                 K(0.20, "io", neck=(-8, 10, -3), head=(-4, 16, -4), jaw=(12,)), K(0.40, "io", base=stand)], sweep=((0, 0.0), (0.08, -22.0, "out"), (0.4, 0.0)))
    # ล้ม: เข่าหน้าทรุด อกกระแทกพื้น แล้วเอียงล้มตะแคง
    clip("death", [K(0, base=stand),
                   K(0.18, "out", root=(0, -0.06, 0), brot=(4, -9, 0), neck=(10, -30, 6), head=(6, -24, 8), jaw=(42,), tail=(0, -30)),
                   K(0.46, "in", body=(0, 0.10, -0.40), brot=(0, 12, -4), chest=(0, 4, 0), neck=(6, -4, 0), head=(0, -4, 0), jaw=(20,), FL=(0.02, 0.24, 0.02, 60), FR=(-0.02, -0.10, 0.02, 70)),
                   K(0.60, "out", body=(0, 0.10, -0.44), neck=(8, 2, 4)),
                   K(0.78, "in", root=(0.16, 0, 0.34), rrot=(0, 0, -36), FL=(0.20, 0.28, -0.30, 34), FR=(-0.04, -0.04, -0.14, 56), BL=(0.14, -0.06, -0.24, 10), BR=(-0.02, -0.18, -0.16, 18)),
                   K(0.94, "lin", root=(0.34, 0, 0.62), rrot=(0, 0, -78), body=(0, 0.06, -0.62), brot=(0, 4, 0), chest=(4, 2, 0), neck=(6, 8, 6), head=(6, 10, 6), jaw=(16,), tail=(0, 0), FL=(0.24, 0.30, -0.46, 20), FR=(-0.06, -0.02, -0.40, 40), BL=(0.20, -0.10, -0.44, 16), BR=(-0.04, -0.34, -0.40, 34)),
                   K(1.04, "out", root=(0.34, 0, 0.56), rrot=(0, 0, -84), neck=(7, 12, 7)),
                   K(1.20, "lin", root=(0.34, 0, 0.57), rrot=(0, 0, -83))], sweep=((0, 0.0), (0.2, 20.0), (0.6, -10.0), (0.95, 26.0), (1.2, 30.0)))
    # ผุดจากเงา: เขานำขึ้นมา ตะกายสองกีบหน้า แล้วสะบัดแผงคอ
    clip("spawn", [K(0, root=(0, 0, -2.55), brot=(0, -30, 0), neck=(0, 30, 0), head=(0, 30, 0), jaw=(0,), tail=(0, -40)),
                   K(0.34, "out", root=(0, 0, -0.62), brot=(0, -26, 0), chest=(0, -8, 0), neck=(0, -6, 0), head=(0, -10, 0), jaw=(34,), FL=(0.04, 0.16, 0.90, 30), FR=(-0.04, 0.10, 0.72, 30)),
                   K(0.54, "in", root=(0, 0, 0.0), brot=(0, 4, 0), chest=(0, 8, 0), body=(0, 0, -0.18), neck=(0, 30, 0), head=(0, 10, 0), jaw=(16,), FL=(0, 0, 0, 0), FR=(0, 0, 0, 0)),
                   K(0.68, "io", body=(0, 0, -0.12), neck=(14, 14, 10), head=(12, 8, 12), jaw=(26,)),
                   K(0.80, "io", neck=(-10, 10, -8), head=(-8, 8, -10)), K(1.0, "io", base=stand)], sweep=((0, 30.0), (0.34, 24.0), (0.56, -26.0, "in"), (1.0, 0.0)), hz=2.4)


build()
