"""เหราเกราะ (แรงค์ S) - ลูกผสมนาคกับจระเข้ สัตว์ศึกของนครจม สวมแผ่นเกราะซ้อนแบบเดียวกับยักษ์เกล็ดทวน คอชูแบบงู หางแบนเป็นใบพาย หนวดยาวลอยน้ำ"""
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

NAME = "haera"
PAL = {0: "#2c3d46", 1: "#4d5d61", 2: "#0c0e14", 3: "#8f9ca8", 4: "#d8cdb8", 5: "#315d74", 6: "#1f2833", 7: "#4a6072", 20: "#283848", 21: "#8c9bab", 24: "#58d0ff"}

# แนวกลางลำตัวจากท้ายทอยถึงปลายหาง: y, z, รัศมีกว้าง, รัศมีสูง
LINE = np.array([(-1.10, 1.235, .130, .135), (-0.90, 1.095, .150, .160), (-0.70, 0.950, .185, .195), (-0.48, 0.830, .265, .245), (-0.22, 0.785, .325, .265), (0.05, 0.765, .315, .250),
                 (0.32, 0.745, .285, .235), (0.60, 0.730, .265, .235), (0.86, 0.705, .200, .210), (1.15, 0.645, .152, .185), (1.50, 0.550, .115, .160), (1.90, 0.455, .085, .130), (2.30, 0.395, .055, .095), (2.65, 0.385, .035, .060), (2.88, 0.415, .018, .028)])
BONES = {
    "root": (None, (0, 0, 0), (0, 0.2, 0)),
    "hips": ("root", (0, 0.60, 0.72), (0, 0.25, 0.76)),
    "spine": ("hips", (0, 0.25, 0.76), (0, -0.12, 0.78)),
    "chest": ("spine", (0, -0.12, 0.78), (0, -0.52, 0.82)),
    "neck1": ("chest", (0, -0.55, 0.84), (0, -0.84, 1.045)),
    "neck2": ("neck1", (0, -0.84, 1.045), (0, -1.12, 1.25)),
    "head": ("neck2", (0, -1.12, 1.25), (0, -1.95, 1.17)),
    "jaw": ("head", (0, -1.20, 1.165), (0, -1.88, 1.06)),
}
_t = [(0.66, 0.725), (0.98, 0.685), (1.28, 0.612), (1.57, 0.532), (1.86, 0.463), (2.13, 0.413), (2.38, 0.388), (2.62, 0.384), (2.88, 0.415)]
BONES.update(HU.tail_bones("hips", [(0, y, z) for y, z in _t]))
for _s, _x in ((".L", 1), (".R", -1)):
    BONES["fleg1" + _s] = ("chest", (0.24 * _x, -0.40, 0.72), (0.50 * _x, -0.24, 0.50))
    BONES["fleg2" + _s] = ("fleg1" + _s, (0.50 * _x, -0.24, 0.50), (0.52 * _x, -0.40, 0.15))
    BONES["fleg3" + _s] = ("fleg2" + _s, (0.52 * _x, -0.40, 0.15), (0.55 * _x, -0.60, 0.0))
    BONES["bleg1" + _s] = ("hips", (0.22 * _x, 0.54, 0.66), (0.50 * _x, 0.36, 0.52))
    BONES["bleg2" + _s] = ("bleg1" + _s, (0.50 * _x, 0.36, 0.52), (0.50 * _x, 0.64, 0.17))
    BONES["bleg3" + _s] = ("bleg2" + _s, (0.50 * _x, 0.64, 0.17), (0.54 * _x, 0.42, 0.0))
    BONES["frill" + _s] = ("head", (0.14 * _x, -1.10, 1.22), (0.40 * _x, -0.86, 1.30))
    for _n, _p in (("wa", [(0.075, -1.86, 1.20), (0.26, -1.90, 1.28), (0.44, -1.72, 1.24), (0.58, -1.46, 1.16)]), ("wb", [(0.10, -1.66, 1.10), (0.24, -1.62, 0.98), (0.36, -1.46, 0.90)])):
        for _i in range(len(_p) - 1):
            _a, _b = _p[_i], _p[_i + 1]
            BONES[f"{_n}{_i + 1}{_s}"] = ("head" if _i == 0 and _n == "wa" else "jaw" if _i == 0 else f"{_n}{_i}{_s}", (_a[0] * _x, _a[1], _a[2]), (_b[0] * _x, _b[1], _b[2]))
TAIL = [f"tail{i + 1}" for i in range(8)]


def along(s):
    """จุดบนแนวกลางลำตัว s = ดัชนีทศนิยมของ LINE -> (จุด, ทิศไปทางหาง, ทิศบน, rx, rz)"""
    n = len(LINE)
    f = lambda q: np.array([np.interp(q, range(n), LINE[:, i]) for i in range(4)])
    a, b, c = f(s - 0.3), f(s), f(s + 0.3)
    t = A._n((0, c[0] - a[0], c[1] - a[1]))
    return np.array((0, b[0], b[1])), t, A._n(np.cross(t, (-1.0, 0, 0))), b[2], b[3]


def band(s0, s1, half, lift=(0.012, 0.045), point=0.06, nu=9, slot=20, trim=3, ridge=0.03, mid=0.0):
    """แผ่นเกราะคาดหลัง จากตำแหน่ง s0 ถึง s1 ของแนวกลางลำตัว ชายหลังแหลมและเผยอทับแผ่นถัดไป มีสันกลาง (mid = 180 คือแผ่นใต้ท้อง)"""
    us = np.concatenate([[0], np.linspace(0.07, 0.93, nu - 2), [1]])
    P = np.zeros((3, nu, 3))
    for j, v in enumerate((0.0, 0.80, 1.0)):
        for i, u in enumerate(us):
            ph = math.radians((2 * u - 1) * half + mid)
            c, t, n, rx, rz = along(s0 + (s1 - s0) * v)
            k = lift[0] + (lift[1] - lift[0]) * v + ridge * max(0.0, 1 - abs(2 * u - 1) * 3.0)
            P[j, i] = c + np.array((1.0, 0, 0)) * math.sin(ph) * (rx + k) + n * math.cos(ph) * (rz + k) + t * point * (1 - abs(2 * u - 1) ** 1.5) * v
    return T.sheet(P, slot, 0.022, trim, rim=(0, 1, 1, 1), ref=along((s0 + s1) / 2)[0])


def build_mesh():
    m = M.Model(NAME, PAL, ao=0.6, ao_scale=1.6)
    cnt = {}

    def add(tag, ch, **kw):
        for c in (ch if isinstance(ch, list) else [ch]):
            c = T.tight(c)
            m.add(c, **kw)
            cnt[tag] = cnt.get(tag, 0) + T.tris_of([c]) * (2 if kw.get("mir") else 1)

    def clay(tag, sc, tris, **kw):
        m.sculpt(sc, tris=tris, **kw)
        cnt[tag] = cnt.get(tag, 0) + T.tris_of(m.chunks[-1:])

    H = {n: np.array(b[1]) for n, b in BONES.items()}
    E = {n: np.array(b[2]) for n, b in BONES.items()}
    # ---- ลำตัวต่อเนื่องจากคอถึงปลายหาง
    b = S.Sculpt(0, voxel=0.024, adapt=0.35, wsoft=0.07)
    bn = ["neck2", "neck2", "neck1", "chest", "chest", "spine", "spine", "hips", "tail1", "tail2", "tail3", "tail5", "tail6", "tail7", "tail8"]
    for i, (y, z, rx, rz) in enumerate(LINE):
        c, t, n, _, _ = along(i)
        L = 0.5 * float(np.hypot(*(LINE[min(i + 1, len(LINE) - 1)][:2] - LINE[max(i - 1, 0)][:2]))) / (2 if i in (0, len(LINE) - 1) else 1) * 1.9
        b.add(S.ell(c, (rx, max(L, 0.1), rz), (math.degrees(math.atan2(t[2], t[1])), 0, 0)), 0.09, bn[i])
    for side in ("f", "b"):
        l1, l2, l3 = side + "leg1.L", side + "leg2.L", side + "leg3.L"
        big = 1.0 if side == "f" else 1.12
        b.add(S.cone(H[l1] + (0.02, 0, 0.0), H[l2], 0.155 * big, 0.098), 0.07, l1, mir=True)
        b.add(S.cone(H[l2], H[l3] + (0, 0, 0.0), 0.098, 0.070), 0.03, l2, mir=True)
        b.add(S.ell(H[l3] * 0.45 + E[l3] * 0.55 + (0, 0, 0.0), (0.105, 0.135, 0.058), (-22, 0, 0)), 0.04, l3, mir=True)
    b.cut(S.halfspace((0, 0, 0.004), (0, 0, 1)), 0.004)
    clay("body", b, 900)
    for side in ("f", "b"):                                   # กรงเล็บ
        e = E[side + "leg3.L"]
        for dx, dy, yw in ((-0.075, 0.045, -0.25), (-0.028, 0.005, -0.08), (0.028, 0.005, 0.12), (0.080, 0.05, 0.35)):
            add("claw", T.lathe([(0.030, 0.0), (0.0, 0.135)], 4, 5, (e[0] + dx, e[1] + dy + 0.03, 0.040), axis=(yw, -1, -0.24)), bone=side + "leg3.L", mir=True)
    # ---- หัว: กะโหลก ปากบนยาว สันคิ้ว จมูกโหนก
    he = S.Sculpt(0, voxel=0.017, adapt=0.3)
    he.add(S.ell((0, -1.200, 1.265), (0.165, 0.200, 0.125)), 0.04, "head")
    he.add(S.ell((0.110, -1.140, 1.190), (0.080, 0.150, 0.100), (0, 0, 8)), 0.04, "head", mir=True)
    he.add(S.box((0, -1.560, 1.205), (0.088, 0.330, 0.058), 0.045, (6, 0, 0)), 0.06, "head")
    he.add(S.ell((0, -1.865, 1.185), (0.098, 0.090, 0.058)), 0.035, "head")
    he.add(S.ell((0.038, -1.895, 1.235), (0.032, 0.045, 0.026)), 0.015, "head", mir=True)
    he.add(S.ell((0.112, -1.290, 1.355), (0.040, 0.165, 0.036), (9, 0, 14)), 0.014, "head", mir=True)
    he.cut(S.ell((0.158, -1.345, 1.300), (0.050, 0.085, 0.032), (8, 0, 16)), 0.010, mir=True)
    he.cut(S.box((0, -1.62, 1.045), (0.30, 0.46, 0.090), 0.0, (7, 0, 0)), 0.012)
    clay("head", he, 460, field=False)
    ja = S.Sculpt(1, voxel=0.017, adapt=0.3)
    ja.add(S.box((0, -1.520, 1.075), (0.082, 0.340, 0.034), 0.030, (8, 0, 0)), 0.03, "jaw")
    ja.add(S.ell((0, -1.825, 1.045), (0.082, 0.075, 0.040)), 0.03, "jaw")
    ja.add(S.ell((0.105, -1.200, 1.110), (0.050, 0.120, 0.060)), 0.04, "jaw", mir=True)
    clay("jaw", ja, 200, field=False)
    add("glow", S.slab([(-0.300, -0.012), (0.10, -0.030), (0.16, 0.012), (0.10, 0.030), (-0.300, 0.012)], 0.03, 24, "yz").xform(S.rot_xyz((7, 0, 0)), (0, -1.38, 1.128)), bone="jaw")         # แสงในลำคอ
    add("glow", S.slab([(-0.070, -0.022), (-0.015, 0.012), (0.060, 0.026), (0.040, -0.004), (-0.010, -0.022)], 0.05, 24, "yz").xform(S.rot_xyz((4, 0, -24)), (0.136, -1.345, 1.300)), bone="head", mir=True)
    for x, y, l, r in ((0.036, -1.918, 0.120, 0.026), (0.078, -1.845, 0.150, 0.031), (0.082, -1.700, 0.090, 0.026), (0.086, -1.575, 0.125, 0.030), (0.092, -1.420, 0.080, 0.026)):
        add("tooth", T.lathe([(r, 0.03), (0.0, -l)], 4, 4, (x, y, 1.142 - 0.12 * (1.62 + y)), axis=(-0.16, 0.04, 1)), bone="head", mir=True)
    for x, y, l, r in ((0.050, -1.880, 0.085, 0.024), (0.090, -1.775, 0.175, 0.030), (0.080, -1.635, 0.085, 0.025), (0.084, -1.495, 0.100, 0.026)):
        add("tooth", T.lathe([(r, -0.03), (0.0, l)], 4, 4, (x, y, 1.088 + (y + 1.55) * 0.14), axis=(0.18, -0.04, 1)), bone="jaw", mir=True)
    # ---- เกราะหัว: แผ่นหน้าผาก + สันจมูก + เขาลู่หลัง (ข้างขวาหัก)
    for y0, y1, w0, w1, z0, z1, pk in ((-1.05, -1.36, 0.170, 0.115, 1.385, 1.345, 0.10), (-1.30, -1.62, 0.105, 0.082, 1.330, 1.272, 0.07), (-1.56, -1.86, 0.080, 0.062, 1.272, 1.245, 0.06)):
        P = []
        for v in (0.0, 0.84, 1.0):
            w, z = w0 + (w1 - w0) * v, z0 + (z1 - z0) * v
            P.append([(w * u, y0 + (y1 - y0) * v - pk * (1 - abs(u) ** 1.3) * v, z + 0.030 * (1 - u * u) - 0.045 * abs(u) ** 2.2) for u in (-1, -0.88, -0.45, 0, 0.45, 0.88, 1)])
        add("mask", T.sheet(P, 20, 0.02, 3, rim=(0, 1, 1, 1), ref=(0, (y0 + y1) / 2, 1.1)), bone="head")
    for sx, q in ((1, 1.0), (-1, 0.52)):
        pts = np.array([(0.105, -1.120, 1.345), (0.160, -0.960, 1.480), (0.205, -0.720, 1.560), (0.215, -0.440, 1.545), (0.170, -0.200, 1.640)]) * (sx, 1, 1)
        P = S.catmull(pts, 13)[: max(4, int(round(13 * q)))]
        r = np.interp(np.linspace(0, q, 6), (0, 0.5, 1), (0.056, 0.038, 0.003))
        add("horn", S.pipe(P[np.linspace(0, len(P) - 1, 6).round().astype(int)], tuple(r), 21, 6, 6), bone="head")
    # ---- แผงเหงือก หนวด
    ry = [[(0.135, -1.10 + 0.012 * i, 1.33 - 0.055 * i), (0.27 + 0.03 * math.sin(i * 0.8), -0.98 + 0.01 * i, 1.40 - 0.095 * i), t] for i, t in enumerate(((0.33, -0.84, 1.55), (0.53, -0.72, 1.52), (0.62, -0.70, 1.28), (0.52, -0.80, 1.03), (0.33, -0.95, 0.92)))]
    add("frill", T.fin(ry, 5, 0.024, 0.40, 4, root=0.5, w=lambda u, v: {"head": np.clip(0.9 - v * 2.2, 0, 1), "frill.L": np.clip(0.1 + v * 2.2, 0, 1)}), mir=True)
    for n, k, r in (("wa", 3, 0.018), ("wb", 2, 0.013)):
        pts = [H[f"{n}1.L"]] + [E[f"{n}{i + 1}.L"] for i in range(k)]
        ch = S.pipe(pts, (r, r * 0.75, r * 0.45, 0.002), 7, 4, 3 * k)
        u = np.repeat(np.linspace(0, 1, 3 * k), 4)
        ch.w = T.chain_w([f"{n}{i + 1}.L" for i in range(k)], u)
        add("whisker", ch, mir=True)
    # ---- แผ่นเกราะคาดหลังซ้อนกัน: แผ่นใหญ่ขอบมุกที่คอ-ไหล่ แล้วเล็กลงและขอบหม่นลงไปทางหาง
    for s0, s1, hf, tr, nu in ((0.15, 1.15, 104, 3, 9), (0.95, 2.05, 100, 3, 9), (1.85, 3.30, 96, 3, 9), (3.00, 4.40, 88, 3, 9), (4.10, 5.40, 82, 7, 9), (5.10, 6.35, 80, 7, 9),
                               (6.05, 7.20, 84, 7, 7), (6.95, 8.10, 92, 7, 7), (7.85, 8.95, 96, 7, 7), (8.70, 9.80, 100, 7, 7)):
        add("band", band(s0, s1, hf, nu=nu, trim=tr, ridge=0.035 if s0 > 1 else 0.02), auto=True)
    add("band", band(1.35, 2.75, 58, nu=7, trim=3, ridge=0.05, mid=180.0, point=0.10), auto=True)                      # แผ่นอกใต้คอ
    X = np.array((1.0, 0, 0))
    for i, q in enumerate(np.linspace(2.45, 12.4, 15)):         # สันเกล็ดสองแถวบนหลัง บรรจบเป็นแถวเดียวที่หาง
        c, t, n, rx, rz = along(q)
        k = math.sin(math.pi * min(1.0, (i + 1.6) / 6.0) * 0.5) * (1.0 - 0.60 * max(0.0, (q - 5.5) / 7.0))
        ph = math.radians(27 * float(np.clip((8.6 - q) / 2.4, 0, 1)))
        for sg in ((1, -1) if ph > 0.05 else (0,)):
            u = n * math.cos(ph) + X * math.sin(ph) * sg
            p = c + X * math.sin(ph) * sg * (rx + 0.03) + n * math.cos(ph) * (rz + 0.032)
            ch = T.spike(p, t, u, 0.050 * k, 0.25 * k, 0.215 * k)
            add("spike", ch, auto=True)
    # ---- ครีบกระโดงคอ + ครีบหาง
    ry = []
    for i, s in enumerate(np.linspace(-0.1, 3.1, 8)):
        c, t, n, rx, rz = along(max(s, 0))
        h = 0.20 + 0.26 * math.sin(math.pi * min(1, (i + 0.7) / 6.5))
        p0 = c + n * (rz + 0.01)
        ry.append([p0, p0 + n * h * 0.55 + t * h * 0.22, p0 + n * h + t * h * 0.75])
    add("sail", T.fin(ry, 5, 0.030, 0.36, 4, root=0.5), auto=True)
    for up, hs in ((1, (0.10, 0.20, 0.30, 0.36, 0.34)), (-1, (0.08, 0.15, 0.22, 0.25, 0.22))):
        ry = []
        for s, h in zip((10.8, 11.6, 12.4, 13.1, 13.7), hs):
            c, t, n, rx, rz = along(s)
            p0 = c + n * up * rz * 0.7
            ry.append([p0, p0 + n * up * h * 0.55 + t * h * 0.35, p0 + n * up * h + t * h * 1.1])
        c, t, n, _, _ = along(13.95)
        ry.append([c, c + t * 0.16 + n * up * 0.03, c + t * 0.36 + n * up * 0.05])
        add("fluke", T.fin(ry, 5, 0.026, 0.34, 4, root=0.5), auto=True)
    ry = []                                                     # ครีบข้างโคนหาง แผ่ออกแนวราบ (เห็นชัดจากกล้องบน)
    for q, l, bk in ((8.05, 0.16, 0.10), (8.65, 0.34, 0.26), (9.25, 0.42, 0.46), (9.85, 0.30, 0.52), (10.3, 0.12, 0.42)):
        c, t, n, rx, rz = along(q)
        p0 = c + X * rx * 0.8
        ry.append([p0, p0 + X * l * 0.6 + t * bk * 0.35 + n * 0.035, p0 + X * l + t * bk - n * 0.03])
    add("sidefin", T.fin(ry, 5, 0.026, 0.38, 4, root=0.5), auto=True, mir=True)
    # ---- เกราะไหล่/สะโพก ครีบศอก
    for l1, L in (("fleg1.L", 0.30), ("bleg1.L", 0.30)):
        d = E[l1] - H[l1]
        add("pauldron", T.lame(H[l1], d, (0.55, 0.0, 0.85), -0.10, L, 0.185, 0.215, 20, 3, 0.022, 88, 0.06, 0.03, 7, 3), bone=l1, mir=True)
    for l2, dy in (("fleg2.L", 1), ("bleg2.L", 1)):
        a, b2 = H[l2], E[l2]
        ry = [[a * (1 - t) + b2 * t + (0.02, 0.055, 0.0), a * (1 - t) + b2 * t + (0.07, 0.10 + l * 0.5, 0.06), a * (1 - t) + b2 * t + (0.11, 0.06 + l, 0.14 - 0.1 * t)] for t, l in ((0.0, 0.24), (0.35, 0.22), (0.7, 0.13))]
        add("fin", T.fin(ry, 7, 0.026, 0.5, 3, root=0.6), bone=l2, mir=True)
    # ---- แสง: ช่องเหงือกที่คอ + จุดเรืองข้างลำตัวแบบปลาน้ำลึก
    for i in range(3):
        c, t, n, rx, rz = along(1.15 + 0.42 * i)
        add("glow", S.slab([(-0.075, -0.008), (0.0, 0.016), (0.075, 0.008), (0.0, -0.014)], 0.03, 24, "yz").xform(S.rot_xyz((62 + math.degrees(math.atan2(t[2], t[1])), 0, 0)), c + (rx * 0.985, 0, 0) - n * rz * 0.52), auto=True, mir=True)
    for i, s in enumerate(np.linspace(3.6, 11.4, 8)):
        c, t, n, rx, rz = along(s)
        a = math.radians(108)
        p = c + np.array((1.0, 0, 0)) * math.sin(a) * (rx + 0.004) + n * math.cos(a) * (rz + 0.004)
        add("glow", T.lathe([(0.0, -0.048), (0.020, 0.0), (0.0, 0.048)], 24, 4, tuple(p), axis=tuple(t)), auto=True, mir=True)
    print("ชิ้นส่วน", cnt, "รวม", sum(cnt.values()))
    return m


class Naga(T.Flow, A.Beast):
    pass


def frill(a, up=0.0):
    """กางแผงเหงือกสองข้าง a องศา (ลบ = หุบ)"""
    return {"@frill.L": (-a, up, 0), "@frill.R": (a, up, 0)}


def animate(rig):
    K, P = A.K, A.merge
    r = Naga(rig, ["hips", "spine", "chest"], {"FL": ("fleg1.L", "fleg2.L", "fleg3.L"), "FR": ("fleg1.R", "fleg2.R", "fleg3.R"), "BL": ("bleg1.L", "bleg2.L", "bleg3.L"), "BR": ("bleg1.R", "bleg2.R", "bleg3.R")},
             neck=["neck1", "neck2", "head"], jaw="jaw", tail=TAIL)
    r.hang(TAIL, stiff=(1100, 420), hang=0, damp=(52, 27), drift=0.05, rad=0.05, limit=(9, 20), firm=True)
    for i, sd in enumerate((".L", ".R")):
        r.hang([f"wa{k}{sd}" for k in (1, 2, 3)], stiff=(120, 70), hang=(6, 10), damp=(13, 9), drift=(0.25, 0.55), phase=0.9 * i, rad=0.02, limit=(34, 34), spill=(0.6 if sd == ".L" else -0.6, -0.8))
        r.hang([f"wb{k}{sd}" for k in (1, 2)], stiff=(120, 74), hang=(8, 12), damp=(13, 9), drift=(0.18, 0.4), phase=1.7 + 0.8 * i, rad=0.02, limit=(34, 34), spill=(0.8 if sd == ".L" else -0.8, -0.6))
        r.hang([f"frill{sd}"], stiff=260, hang=0, damp=13, drift=0.10, phase=0.5 * i, limit=26)
    r.solid("neck2", "head", 0.16)
    st = dict(body=(0, 0, -0.03), chest=(0, 3, 0), neck=(0, -10, 0), head=(0, 10, 0), jaw=(7,), tail=(0, 8))
    r.breathe("idle", 2.4, st, amp=0.022, wave=(7, 3), look=9, jaw=7, fk=lambda p: frill(6 * math.sin(2 * math.pi * p)))
    # คลานเร็วแบบจระเข้ยกตัว: ลำตัวเลื้อยซ้ายขวา หางสวนจังหวะ
    r.wind = (0, 1.6, 0.2)
    r.gait("move", 0.60, {"FL": 0.0, "BR": 0.06, "FR": 0.50, "BL": 0.56}, stride=0.88, lift=0.17, duty=0.52, base=dict(body=(0, 0, -0.10), chest=(0, 4, 0), neck=(0, -2, 0), head=(0, 6, 0), jaw=(12,), tail=(0, 14)),
           bob=0.028, pitch=2.5, flex=2.0, sway=8.5, nod=2.5, wave=(12, 3), jaw=5, toe=32, fk=lambda p: frill(-12))
    # ---- กัด: ขดคอแบบงู ค้าง แล้วพุ่งงับกวาดจากขวาไปซ้าย สะบัดหัว
    r.clip("attack1", [
        K(0, base=st, fk=frill(0)),
        K(0.34, "io", base=P(st, body=(-0.05, -0.22, -0.12), brot=(-10, 4, 0), chest=(-26, 4, 6), neck=(-34, -54, 0), head=(26, 44, -8), jaw=(20,), tail=(26, 24), FL=(0, 0.02, 0, 0), FR=(0.02, 0.0, 0, 0)), fk=frill(26)),
        K(0.60, "lin", base=P(st, body=(-0.06, -0.28, -0.15), brot=(-13, 5, 0), chest=(-30, 5, 8), neck=(-38, -62, 0), head=(30, 48, -10), jaw=(40,), tail=(32, 30), FL=(0, 0.02, 0, 0), FR=(0.02, 0.0, 0, 0)), fk=frill(34)),
        K(0.70, "in", base=P(st, root=(0, 0.30, 0), body=(0.02, 0.24, 0.0), brot=(4, -4, 0), chest=(4, -6, 0), neck=(0, 28, 0), head=(4, -30, 6), jaw=(52,), tail=(-8, 4), FL=(0, 0.30, 0.16, 18), FR=(0, 0.10, 0, 10), BL=(0, -0.22, 0, 26), BR=(0, -0.16, 0, 22)), fk=frill(-6)),
        K(0.77, "lin", base=P(st, root=(0.02, 0.46, 0), body=(0.06, 0.26, -0.08), brot=(12, 4, 0), chest=(20, 4, -4), neck=(24, 26, 0), head=(14, -12, 14), jaw=(1,), tail=(-26, -6), FL=(0, 0.20, 0, 0), FR=(0, -0.06, 0, 14), BL=(0, -0.24, 0, 28), BR=(0, -0.16, 0, 20)), fk=frill(-16)),
        K(0.90, "out", base=P(st, root=(0.02, 0.48, 0), body=(0.08, 0.20, -0.10), brot=(16, 5, 0), chest=(30, 6, -8), neck=(40, 18, 0), head=(26, 2, 26), jaw=(3,), tail=(-36, -4), FL=(0, 0.16, 0, 0), FR=(0, -0.08, 0, 14), BL=(0, -0.24, 0, 26), BR=(0, -0.16, 0, 18)), fk=frill(-10)),
        K(1.04, "io", base=P(st, root=(0, 0.42, 0), body=(0, 0.10, -0.07), brot=(6, 4, 0), chest=(6, 5, 4), neck=(4, 6, 0), head=(-10, 10, -18), jaw=(5,), tail=(-4, 6), FL=(0, 0.10, 0, 0), FR=(0, -0.04, 0, 6), BL=(0, -0.16, 0, 14), BR=(0, -0.10, 0, 8)), fk=frill(6)),
        K(1.24, "io", base=P(st, root=(0, 0.20, 0), body=(0, 0.0, -0.05), neck=(0, -6, 0), head=(0, 10, 4), jaw=(8,), FL=(0, 0.06, 0.07, 12), BR=(0, -0.04, 0.05, 10)), fk=frill(2)),
        K(1.50, "io", base=st, fk=frill(0))])
    # ---- ฟาดหาง: ขดตัวสะสมแรง แล้วเหวี่ยงทั้งตัวหนึ่งรอบ หางกวาดเป็นวงกว้าง
    air = dict(FL=(-0.04, 0.02, 0.24, 14), FR=(0.04, 0.02, 0.22, 14), BL=(0, 0, 0.05, 20), BR=(0, 0, 0.05, 20))
    r.clip("attack2", [
        K(0, base=st, fk=frill(0)),
        K(0.36, "io", base=P(st, rrot=(-26, 0, 0), body=(0.04, 0.0, -0.18), brot=(-8, 0, -6), chest=(-30, 6, -6), neck=(-34, 4, 0), head=(-16, 6, 0), jaw=(10,), tail=(-90, 6)), fk=frill(-14)),
        K(0.68, "lin", base=P(st, rrot=(-34, 0, 0), body=(0.05, 0.0, -0.23), brot=(-10, 0, -8), chest=(-36, 7, -8), neck=(-42, 6, 0), head=(-20, 6, 0), jaw=(16,), tail=(-118, 10)), fk=frill(-20)),
        K(0.77, "in", base=P(st, rrot=(24, 0, 2), body=(0.02, 0, -0.02), brot=(-2, -2, 2), chest=(-6, 0, 0), neck=(-8, 2, 0), head=(-2, 2, 0), jaw=(28,), tail=(-92, 5), **{k: tuple(x * 0.6 for x in v) for k, v in air.items()}), fk=frill(10)),
        K(0.92, "lin", base=P(st, rrot=(240, 0, 6), body=(0, 0, 0.09), brot=(6, -5, 12), chest=(30, -4, 8), neck=(34, 0, 0), head=(16, 0, 0), jaw=(38,), tail=(-30, 0), **air), fk=frill(30)),
        K(1.03, "out", base=P(st, rrot=(352, 0, 0), body=(0, 0, -0.10), brot=(4, 3, -4), chest=(16, 3, -4), neck=(18, 4, 0), head=(8, 4, 0), jaw=(22,), tail=(30, 4)), fk=frill(16)),
        K(1.18, "out", base=P(st, rrot=(372, 0, 0), body=(0.03, 0, -0.15), brot=(6, 2, -5), chest=(20, 2, -4), neck=(16, 2, 0), head=(4, 6, 0), jaw=(12,), tail=(56, 8)), fk=frill(4)),
        K(1.62, "io", base=P(st, rrot=(360, 0, 0)), fk=frill(0))])
    # ---- พ่นลำน้ำ: ยืดคอสูดน้ำ แผงเหงือกกาง ค้าง แล้วฟาดหัวลงพ่นต่อเนื่อง ตัวถูกแรงถีบดันถอย
    jet = P(st, root=(0, 0.06, 0), body=(0, 0.10, -0.13), brot=(0, 3, 0), chest=(0, 10, 0), neck=(0, 16, 0), head=(0, -20, 0), jaw=(48,), tail=(0, 20), BL=(0, -0.10, 0, 16), BR=(0, -0.10, 0, 16))
    r.clip("attack3", [
        K(0, base=st, fk=frill(0)),
        K(0.42, "io", base=P(st, body=(0, -0.14, 0.02), brot=(0, -10, 0), chest=(0, -16, 0), neck=(0, -50, 0), head=(0, 34, 0), jaw=(26,), tail=(0, -6), FL=(0, 0.0, 0.0, 14), FR=(0, 0.0, 0.0, 14)), fk=frill(30)),
        K(0.80, "lin", base=P(st, body=(0, -0.20, 0.03), brot=(0, -14, 0), chest=(0, -20, 0), neck=(0, -62, 0), head=(0, 52, 0), jaw=(3,), tail=(0, -10), FL=(0, 0.0, 0.02, 20), FR=(0, 0.0, 0.02, 20)), fk=frill(44)),
        K(0.90, "in", base=jet, fk=frill(-18)),
        K(0.98, "out", base=P(jet, root=(0, 0.0, 0), body=(0, 0.02, -0.15), neck=(0, 12, 0), head=(0, -14, 0)), fk=frill(-8)),
        K(1.12, "io", base=P(jet, root=(0, -0.05, 0), body=(0, -0.02, -0.15), neck=(3, 14, 0), head=(2, -17, 3)), fk=frill(-14)),
        K(1.26, "io", base=P(jet, root=(0, -0.09, 0), body=(0, -0.05, -0.16), neck=(-3, 12, 0), head=(-2, -14, -3)), fk=frill(-8)),
        K(1.42, "io", base=P(jet, root=(0, -0.12, 0), body=(0, -0.07, -0.15), neck=(0, 13, 0), head=(0, -16, 0), jaw=(44,)), fk=frill(-12)),
        K(1.62, "io", base=P(st, root=(0, -0.10, 0), body=(0, -0.02, -0.08), neck=(0, 14, 0), head=(0, 14, 0), jaw=(16,)), fk=frill(4)),
        K(1.98, "io", base=st, fk=frill(0))])
    r.clip("hit", [K(0, base=st, fk=frill(0)), K(0.07, "out", base=P(st, root=(0, -0.12, 0), body=(0.04, -0.08, 0.03), brot=(-6, -6, 8), chest=(-16, -8, 6), neck=(-24, -30, 0), head=(-12, -12, 16), jaw=(34,), tail=(24, -10)), fk=frill(30)),
                   K(0.38, "io", base=st, fk=frill(0))])
    # ---- ตาย: ผงาดคอร้อง แล้วล้มตะแคง หางฟาดพื้นตามทีหลัง
    r.floor = 0.02
    r.limp = lambda t: 1.0 if t < 0.55 else max(0.08, 1 - (t - 0.55) / 0.3)
    r.gust = lambda t: (0, 0, -7.0 * min(1.0, max(0.0, (t - 0.55) / 0.3)))      # หนวดหมดแรง ตกลงกองกับพื้น
    r.clip("death", [K(0, base=st, fk=frill(0)), K(0.20, "out", base=P(st, body=(0, -0.12, 0.05), brot=(0, -14, 0), chest=(-8, -16, 0), neck=(-20, -56, 0), head=(-8, 6, 12), jaw=(50,), tail=(14, -12), FL=(0, 0.05, 0.16, 20)), fk=frill(38)),
                     K(0.44, "io", base=P(st, body=(-0.04, -0.06, -0.02), brot=(4, -8, -14), chest=(10, -6, -10), neck=(20, -36, 0), head=(12, 10, -14), jaw=(42,), tail=(-16, 0), FL=(0, 0.05, 0.08, 20)), fk=frill(26)),
                     K(0.80, "in", base=P(st, root=(0.42, 0, 0.05), rrot=(6, 0, -84), body=(0.42, 0, 0.0), brot=(0, 0, 0), chest=(4, 0, 0), neck=(-4, 22, 0), head=(-6, 14, 0), jaw=(26,), tail=(34, -6),
                              FL=(0.64, 0.20, 0.10, 30), FR=(0.02, 0.04, 0.0, 34), BL=(0.66, -0.14, 0.08, 34), BR=(0.0, -0.08, 0.0, 40)), fk=frill(-8)),
                     K(0.90, "out", base=P(st, root=(0.42, 0, 0.05), rrot=(8, 0, -80), body=(0.42, 0, 0.03), chest=(8, 0, 0), neck=(-6, 14, 0), head=(-10, 6, 0), jaw=(30,), tail=(26, -8),
                              FL=(0.68, 0.22, 0.14, 34), FR=(0.02, 0.06, 0.04, 40), BL=(0.70, -0.16, 0.12, 40), BR=(0.0, -0.10, 0.04, 46)), fk=frill(4)),
                     K(1.08, "in", base=P(st, root=(0.42, 0, 0.05), rrot=(9, 0, -84), body=(0.42, 0, 0.0), chest=(2, 0, 0), neck=(-8, 26, 0), head=(-10, 12, 0), jaw=(18,), tail=(22, -14),
                              FL=(0.64, 0.18, 0.06, 26), FR=(0.02, 0.0, 0.0, 30), BL=(0.66, -0.16, 0.04, 30), BR=(0.0, -0.06, 0.0, 34)), fk=frill(-12)),
                     K(1.50, "out", base=P(st, root=(0.42, 0, 0.05), rrot=(9, 0, -84), body=(0.42, 0, 0.0), chest=(3, 0, 0), neck=(-7, 30, 0), head=(-9, 12, 0), jaw=(12,), tail=(22, -18),
                              FL=(0.64, 0.16, 0.06, 26), FR=(0.02, -0.02, 0.0, 30), BL=(0.66, -0.16, 0.04, 30), BR=(0.0, -0.06, 0.0, 34)), fk=frill(-16))])
    # ---- เกิด: พุ่งหัวขึ้นจากผิวน้ำ ฟาดลำตัวลง สลัดน้ำ
    r.floor = None
    r.clip("spawn", [K(0, base=P(st, root=(0, -0.55, -2.35), rrot=(0, -52, 0), neck=(0, 6, 0), head=(0, 10, 0), jaw=(4,), tail=(0, -16)), fk=frill(-24)),
                     K(0.30, "out", base=P(st, root=(0, -0.20, -0.34), rrot=(0, -36, 0), chest=(0, -8, 0), neck=(0, -20, 0), head=(0, 4, 0), jaw=(46,), tail=(0, -22), FL=(0, 0.16, 0.22, 40), FR=(0, 0.10, 0.28, 40)), fk=frill(34)),
                     K(0.42, "lin", base=P(st, root=(0, -0.14, -0.24), rrot=(0, -32, 0), chest=(0, -8, 0), neck=(0, -14, 0), head=(0, 2, 0), jaw=(50,), tail=(0, -22), FL=(0, 0.18, 0.24, 40), FR=(0, 0.12, 0.30, 40)), fk=frill(38)),
                     K(0.58, "in", base=P(st, rrot=(0, 0, 0), body=(0, 0.02, -0.20), brot=(0, 3, 0), chest=(0, 6, 0), neck=(0, 12, 0), head=(0, -6, 0), jaw=(14,), tail=(0, 26)), fk=frill(-10)),
                     K(0.76, "io", base=P(st, body=(0, 0, -0.06), brot=(5, 0, 8), chest=(14, 0, 8), neck=(22, -8, 0), head=(12, 6, 22), jaw=(12,), tail=(-22, 14)), fk=frill(22)),
                     K(0.90, "io", base=P(st, body=(0, 0, -0.03), brot=(-4, 0, -7), chest=(-12, 0, -7), neck=(-20, -10, 0), head=(-10, 6, -20), jaw=(12,), tail=(20, 12)), fk=frill(18)),
                     K(1.15, "io", base=st, fk=frill(0))])


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = build_mesh()
    ob = m.build(rig)
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=1.65, radius=0.85, eye=1.25, walkSpeed=round(0.88 / (0.52 * 0.60), 2), attacks=dict(
        attack1=dict(dur=1.50, hit=[0.75], shape="arc", range=3.6, arc=120),
        attack2=dict(dur=1.62, hit=[0.88], shape="circle", range=3.7),
        attack3=dict(dur=1.98, hit=[0.95, 1.15, 1.35], shape="line", range=9.0, width=1.3))))
    print(NAME, "tris", ob["tris"], "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


if __name__ == "__main__":
    build()
