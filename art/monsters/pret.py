"""เปรตเสียดฟ้า (แรงค์ S) - ผีอดอยากสูงเท่ายอดตาล จมอยู่ก้นเมืองจนปะการังขึ้นบ่า มือใหญ่เท่าใบลาน ปากเท่ารูเข็ม
กลืนแสงโคมไฟเข้าไปแต่ผ่านปากเล็กออกมาไม่ได้ แสงจึงค้างอยู่ในลำคอยาว"""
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

NAME = "pret"
PAL = {0: "#3a5560", 1: "#6b909c", 2: "#0a0c11", 3: "#1a2732", 4: "#345064", 5: "#23303f", 6: "#4d6272", 7: "#8aa3aa", 24: "#58d0ff"}

# ---------------------------------------------------------------- โครง (เมตร ขนาดจริง ยืดตรง ~5.5 ม.)
V = lambda *a: np.array(a, float)
SH, ARM = V(0.45, 0.02, 3.80), V(0.7071, 0, -0.7071)
EL = SH + ARM * 1.16
FO = A._n(V(0.70, -0.06, -0.71))
WR = EL + FO * 1.24
GR, PN = A._n(V(0, -1, 0) - FO * float(V(0, -1, 0) @ FO)), None      # แกนนิ้วโป้ง (หน้า)
PN = A._n(np.cross(GR, FO))                                            # ฝ่ามือหันเข้าตัว
if PN[0] > 0:
    PN = -PN
HAND = lambda along, side, palm=0.0: WR + FO * along + GR * side + PN * palm


def ray(deg):
    a = math.radians(deg)
    return FO * math.cos(a) + GR * math.sin(a)


BONES = {
    "root": (None, (0, 0, 0), (0, 0.4, 0)),
    "hips": ("root", (0, 0.02, 2.62), (0, 0.02, 2.88)),
    "spine": ("hips", (0, 0.02, 2.88), (0, 0.03, 3.26)),
    "chest": ("spine", (0, 0.03, 3.26), (0, 0.04, 3.84)),
    "neck": ("chest", (0, 0.05, 3.92), (0, 0.03, 4.22)),
    "neck2": ("neck", (0, 0.03, 4.22), (0, 0.00, 4.51)),
    "neck3": ("neck2", (0, 0.00, 4.51), (0, -0.01, 4.80)),
    "head": ("neck3", (0, -0.01, 4.80), (0, -0.01, 5.50)),
}
for _s, _x in ((".L", 1), (".R", -1)):
    _m = V(_x, 1, 1)
    q = lambda p: tuple(float(v) for v in np.asarray(p) * _m)
    BONES["shoulder" + _s] = ("chest", (0.08 * _x, 0.02, 3.82), q(SH * (0.94, 1, 1)))
    BONES["upperarm" + _s] = ("shoulder" + _s, q(SH), q(EL))
    BONES["forearm" + _s] = ("upperarm" + _s, q(EL), q(WR))
    BONES["hand" + _s] = ("forearm" + _s, q(WR), q(WR + FO * 0.34))
    BONES["grip" + _s] = ("hand" + _s, q(WR + FO * 0.2), q(WR + FO * 0.2 + V(0, -0.3, 0)))
    for _f, _a, _o in (("fgA", 15, 0.085), ("fgB", -19, -0.095)):
        _p0, _d = HAND(0.33, _o), ray(_a)
        BONES[_f + "1" + _s] = ("hand" + _s, q(_p0), q(_p0 + _d * 0.40))
        BONES[_f + "2" + _s] = (_f + "1" + _s, q(_p0 + _d * 0.40), q(_p0 + _d * 0.88))
    BONES["thumb" + _s] = ("hand" + _s, q(HAND(0.10, 0.11)), q(HAND(0.10, 0.11) + ray(58) * 0.5))
    BONES["thigh" + _s] = ("hips", (0.19 * _x, 0.02, 2.55), (0.22 * _x, -0.03, 1.40))
    BONES["shin" + _s] = ("thigh" + _s, (0.22 * _x, -0.03, 1.40), (0.24 * _x, 0.07, 0.20))
    BONES["foot" + _s] = ("shin" + _s, (0.24 * _x, 0.07, 0.20), (0.26 * _x, -0.40, 0.03))
HAIR = {"R": [(-0.215, -0.06, 5.12), (-0.262, -0.10, 4.66), (-0.250, -0.12, 4.20), (-0.215, -0.13, 3.66)],
        "C": [(0, 0.20, 5.14), (0, 0.27, 4.66), (0, 0.31, 4.20), (0, 0.33, 3.72)],
        "L": [(0.215, -0.06, 5.12), (0.262, -0.10, 4.66), (0.250, -0.12, 4.20), (0.215, -0.13, 3.66)]}
for _k, _p in HAIR.items():
    BONES.update(HU.tail_bones("head", _p, "hair" + _k))
BONES.update(HU.tail_bones("hips", [(0, -0.20, 2.62), (0, -0.25, 2.12), (0, -0.27, 1.56)], "ragF"))
BONES.update(HU.tail_bones("hips", [(0, 0.22, 2.62), (0, 0.29, 2.08), (0, 0.33, 1.40)], "ragB"))
CH = {k: [f"hair{k}{i + 1}" for i in range(3)] for k in HAIR}
U = 1 / (3.92 / 1.42)                                                  # เมตร -> หน่วยท่าทาง


def coral(m_add, base, d, size, seed):
    """กิ่งปะการังซีดแตกง่าม 2 ชั้น"""
    rg = np.random.default_rng(seed)
    d = A._n(d)
    side = A._n(np.cross(d, (0.2, 1, 0.1)))
    fwd = np.cross(side, d)
    p0 = np.asarray(base, float)
    mid = p0 + d * size * 0.45
    out = [S.pipe([p0 - d * 0.05, mid], (size * 0.115, size * 0.080), 7, 4, 2, cap=False)]
    for k in range(3):
        a = 2.1 * k + rg.uniform(0, 0.8)
        q = A._n(d * 0.85 + (side * math.cos(a) + fwd * math.sin(a)) * rg.uniform(0.55, 0.85))
        l = size * rg.uniform(0.42, 0.72)
        e = mid + q * l * 0.5
        out.append(S.pipe([mid - q * 0.02, e, e + A._n(q + d * 0.7) * l * 0.55], (size * 0.080, size * 0.060, size * 0.028), 7, 3, 3))
    return out


def build_mesh():
    m = M.Model(NAME, PAL, ao=0.62, ao_scale=2.6)
    cnt = {}

    def add(tag, ch, **kw):
        for c in (ch if isinstance(ch, list) else [ch]):
            c = T.tight(c)
            m.add(c, **kw)
            cnt[tag] = cnt.get(tag, 0) + T.tris_of([c]) * (2 if kw.get("mir") else 1)

    def clay(tag, sc, tris, **kw):
        m.sculpt(sc, tris=tris, **kw)
        cnt[tag] = cnt.get(tag, 0) + T.tris_of(m.chunks[-1:])

    # ---- ร่างผอมแห้ง: ซี่โครงโก่ง ท้องยุบ เชิงกรานกาง ข้อโปน
    b = S.Sculpt(0, voxel=0.030, adapt=0.35, wsoft=0.07)
    b.add(S.ell((0, 0.02, 2.60), (0.215, 0.150, 0.150)), 0.05, "hips")
    b.add(S.ell((0.165, -0.02, 2.725), (0.075, 0.075, 0.140), (0, 26, 0)), 0.06, "hips", mir=True)
    b.add(S.cone((0, 0.075, 2.66), (0, 0.085, 3.12), 0.115, 0.105), 0.08, "spine")
    b.add(S.ell((0, 0.040, 3.500), (0.345, 0.255, 0.430)), 0.09, "chest")
    b.add(S.ell((0, 0.110, 3.780), (0.360, 0.185, 0.150)), 0.10, "chest")
    b.cut(S.ell((0, -0.225, 3.035), (0.205, 0.225, 0.250)), 0.05)
    b.add(S.cone((0, -0.185, 3.70), (0, -0.215, 3.36), 0.040, 0.028), 0.05, "chest")
    b.add(S.cone((0.05, -0.120, 3.880), (0.430, -0.010, 3.915), 0.034, 0.040), 0.045, "chest", mir=True)
    b.add(S.ell((0.230, 0.245, 3.640), (0.125, 0.055, 0.215), (12, 0, -14)), 0.05, "chest", mir=True)
    b.add(S.ell(SH + (0.01, 0, 0.015), (0.125, 0.115, 0.115)), 0.06, "shoulder.L", mir=True)
    b.add(S.cone(SH, EL, 0.088, 0.056), 0.06, "upperarm.L", mir=True)
    b.add(S.ball(EL, 0.082), 0.05, "forearm.L", mir=True)
    b.add(S.cone(EL, EL + FO * 0.45, 0.072, 0.066), 0.04, "forearm.L", mir=True)
    b.add(S.cone(EL + FO * 0.45, WR, 0.066, 0.045), 0.04, "forearm.L", mir=True)
    b.add(S.ball(WR, 0.062), 0.04, "hand.L", mir=True)
    H = {n: np.array(v[1]) for n, v in BONES.items()}
    b.add(S.cone(H["thigh.L"], H["shin.L"], 0.118, 0.066), 0.07, "thigh.L", mir=True)
    b.add(S.ell(H["shin.L"] + (0, -0.02, 0), (0.092, 0.100, 0.115)), 0.05, "shin.L", mir=True)
    b.add(S.cone(H["shin.L"], H["foot.L"], 0.070, 0.048), 0.05, "shin.L", mir=True)
    b.add(S.ell((0.228, 0.055, 1.02), (0.062, 0.070, 0.240)), 0.06, "shin.L", mir=True)
    b.add(S.ell((0.24, 0.085, 0.085), (0.075, 0.115, 0.085)), 0.05, "foot.L", mir=True)
    b.add(S.ell((0.252, -0.165, 0.062), (0.090, 0.235, 0.052), (-9, 0, 0)), 0.07, "foot.L", mir=True)
    nk = [(0, 0.075, 3.84), (0, 0.045, 4.20), (0, 0.010, 4.52), (0, 0.000, 4.86)]
    for i, (r0, r1) in enumerate(((0.112, 0.082), (0.082, 0.076), (0.076, 0.084))):
        b.add(S.cone(nk[i], nk[i + 1], r0, r1), 0.05, ("neck", "neck2", "neck3")[i])
    b.cut(S.halfspace((0, 0, 0.004), (0, 0, 1)), 0.004)
    clay("body", b, 1250)
    for dx, l in ((-0.062, 0.17), (-0.018, 0.19), (0.028, 0.17), (0.070, 0.13)):                        # นิ้วเท้ายาว
        add("toe", T.lathe([(0.030, 0.0), (0.026, l * 0.6), (0.0, l + 0.03)], 1, 4, (0.258 + dx, -0.350 + abs(dx - 0.0) * 0.4, 0.040), axis=(dx * 2.2, -1, -0.13)), bone="foot.L", mir=True)
    # ---- ซี่โครงนูน + สันหลังเป็นปุ่ม
    rc = S.Sculpt(0)
    rc.add(S.ell((0, 0.040, 3.500), (0.345, 0.255, 0.430)), 0.09)
    rc.add(S.ell((0, 0.110, 3.780), (0.360, 0.185, 0.150)), 0.10)
    for i in range(6):
        z0 = 3.800 - 0.105 * i
        ph = np.radians(np.linspace(24, (156, 160, 158, 150, 136, 114)[i], 6))
        P = [T.land(rc, (math.sin(t) * 0.7, 0.04 + math.cos(t) * 0.7, z0 + 0.055 - 0.17 * t / math.pi), (-math.sin(t), -math.cos(t), 0), -0.002) for t in ph]
        add("rib", S.pipe(P, (0.010, 0.027, 0.031, 0.028, 0.010), 1, 4, 6, cap=False), bone="chest", mir=True)
    for i, z in enumerate(np.linspace(2.66, 4.62, 15)):
        p = np.array(T.land(b, (0, 1.0, z), (0, -1, 0)))
        k = 0.62 + 0.55 * math.exp(-((z - 3.72) / 0.42) ** 2)
        if z > 4.0:
            k *= 0.72
        add("spine", T.spike(p - (0, 0.012, 0), (0, 0.10, -1), (0, 1, 0.10), 0.052 * k, 0.115 * k, 0.095 * k, (7, 1)), auto=True)
    # ---- มือใบลาน: ฝ่ามือแบน นิ้วยาวเป็นใบคม พังผืดจีบ
    pa = S.Sculpt(0, voxel=0.021, adapt=0.35)
    pa.add(S.cone(WR, HAND(0.10, 0), 0.058, 0.080), 0.03, "hand.L")
    for o, a in ((0.110, 15), (0.045, 8), (-0.025, -4), (-0.100, -16)):
        pa.add(S.cone(HAND(0.06, o * 0.4), HAND(0.33, o), 0.050, 0.046), 0.035, "hand.L")
    pa.add(S.cone(HAND(0.04, 0.04), HAND(0.11, 0.115), 0.055, 0.044), 0.03, "hand.L")
    clay("hand", pa, 130, field=False)
    m.chunks.append(m.chunks[-1].mirrored())
    cnt["hand"] += T.tris_of(m.chunks[-1:])
    tips, rays_ = [(26, 0.80), (9, 0.98), (-9, 0.95), (-29, 0.78)], []
    for i, (a, L) in enumerate(tips):
        o = (0.112, 0.045, -0.025, -0.100)[i]
        p0, d = HAND(0.30, o, 0.0), ray(a)
        P = [p0, p0 + d * L * 0.30 - PN * 0.055, p0 + d * L * 0.55 - PN * 0.035, p0 + d * L * 0.80 + PN * 0.03, p0 + d * L + PN * 0.13]
        bn = ("fgA", "fgB")[i // 2]
        f = S.pipe(P, (0.048, 0.034, 0.042, 0.029, 0.0), 1, 4, 8, cap=False)
        t = np.repeat(np.linspace(0, 1, 8), 4)
        f.w = T.chain_w(["hand.L", bn + "1.L", bn + "2.L"], np.clip(t * 0.86 + 0.10, 0, 1))
        add("finger", f, mir=True)
        rays_.append([HAND(0.16, o * 0.8), p0 + d * L * 0.30 - PN * 0.01, p0 + d * L * 0.62])
    wf = lambda u, v: {"hand.L": np.clip(1 - v * 2.4, 0, 1), "fgA1.L": np.clip(v * 2.4, 0, 1) * np.clip((0.66 - u) / 0.32, 0, 1), "fgB1.L": np.clip(v * 2.4, 0, 1) * np.clip((u - 0.34) / 0.32, 0, 1)}
    add("web", T.fin(rays_, 4, 0.022, 0.30, 4, col=(0.5, 1.0), w=wf, root=0.7), mir=True)
    p0, d = HAND(0.10, 0.115), ray(58)
    add("finger", S.pipe([p0, p0 + d * 0.22 - PN * 0.02, p0 + d * 0.40 + PN * 0.03, p0 + d * 0.56 + PN * 0.12], (0.046, 0.038, 0.030, 0.0), 1, 4, 5, cap=False), bone="thumb.L", mir=True)
    # ---- หัว: หน้าซีดยาว เบ้าตาลึกตกหางตา แก้มตอบ ปากเท่ารูเข็มมีรอยย่นรอบ
    he = S.Sculpt(1, voxel=0.0165, adapt=0.25)
    he.add(S.ell((0, 0.015, 5.235), (0.165, 0.205, 0.215)), 0.04, "head")
    he.add(S.ell((0, -0.075, 5.045), (0.112, 0.118, 0.205)), 0.07, "head")
    he.add(S.ell((0.098, -0.095, 5.080), (0.030, 0.070, 0.034), (0, 24, 0)), 0.04, "head", mir=True)
    he.add(S.ell((0.060, -0.165, 5.262), (0.074, 0.046, 0.026), (0, 26, 0)), 0.045, "head", mir=True)
    he.cut(S.ell((0.068, -0.215, 5.158), (0.046, 0.105, 0.082), (0, 20, 0)), 0.020, mir=True)
    he.cut(S.ell((0.105, -0.165, 4.985), (0.042, 0.075, 0.085), (0, -14, 0)), 0.035, mir=True)
    he.add(S.cone((0, -0.178, 5.180), (0, -0.206, 5.070), 0.018, 0.022), 0.03, "head")
    he.add(S.ell((0, -0.172, 4.925), (0.034, 0.050, 0.034)), 0.030, "head")
    clay("head", he, 400, field=False)
    crease = lambda t: 1.0 - 0.26 * (0.5 + 0.5 * math.cos(6 * t))
    add("head", T.lathe([(0.034, -0.016), (0.020, 0.012), (0.0085, 0.016), (0.0, -0.006)], 1, 12, (0, -0.2125, 4.925), axis=(0, -1, -0.05), fslots=[1, 1, 2], notch=crease), bone="head")
    for x in (1, -1):
        add("eyehole", T.lathe([(0.078, 0.0), (0.0, 0.006)], 2, 7, (0.070 * x, -0.128, 5.156), axis=(0.22 * x, -1, 0)), bone="head")
    add("glow", T.lathe([(0.0, -0.012), (0.0135, 0.0), (0.0, 0.012)], 24, 6, (0.063, -0.150, 5.150), axis=(0, -1, 0)), bone="head", mir=True)
    # ---- แสงค้างในลำคอ: ก้อนแสงนูน + รอยปริเป็นขั้น ๆ
    for i, z in enumerate((4.06, 4.17, 4.28, 4.39, 4.50, 4.61, 4.72)):
        k = (0.55, 0.85, 1.15, 1.35, 1.15, 0.8, 0.5)[i]
        a = math.radians(38)
        p = np.array(T.land(b, (math.sin(a), 0.03 - math.cos(a), z), (-math.sin(a), math.cos(a), 0)))
        add("glow", T.lathe([(0.0, -0.052 * k), (0.017 * k, 0.0), (0.0, 0.052 * k)], 24, 4, tuple(p), axis=(math.cos(a), math.sin(a), 0.42)), auto=True, mir=True)
    # ---- ม่านผม: แหวกหน้า ยาวไม่เท่ากัน ทิ้งตัวตามแรงโน้มถ่วง
    az = np.radians([-141, -124, -101, -73, -45, -14, 18, 49, 78, 104, 126, 142])       # 0 = หลัง
    ln = [1.30, 1.92, 1.46, 1.70, 1.34, 1.62, 1.44, 1.66, 1.38, 1.78, 2.02, 1.18]
    ry = []
    for a, l in zip(az, ln):
        s_, c_ = math.sin(a), math.cos(a)
        ry.append([(0.030 * s_, 0.03 + 0.035 * c_, 5.478), (0.150 * s_, 0.012 + 0.185 * c_, 5.392), (0.212 * s_, 0.010 + 0.245 * c_, 5.150), (0.256 * s_, 0.020 + 0.280 * c_, 5.150 - (l - 0.35) * 0.5), (0.215 * s_, 0.0 + 0.275 * c_, 5.392 - l)])
    base = T.web_w([CH["R"], CH["C"], CH["L"]], (0.10, 0.5, 0.90))

    def hw(u, v):
        k = np.clip((v - 0.26) / 0.20, 0, 1)
        o = {n: w * k for n, w in base(u, np.clip((v - 0.26) / 0.74, 0, 1)).items()}
        o["head"] = 1 - k
        return o

    add("hair", T.fin(ry, 3, 0.050, [0.22, 0.46, 0.70, 0.42, 0.28, 0.52, 0.30, 0.44, 0.72, 0.48, 0.22], 7, col=(0.34, 1.0), w=hw, root=0.75))
    for a, z0, l in ((-112, 5.02, 1.05), (-58, 5.08, 0.95), (3, 5.10, 1.05), (64, 5.05, 1.12), (114, 5.0, 1.2)):          # ปอยผมจับแสงขอบ
        s_, c_ = math.sin(math.radians(a)), math.cos(math.radians(a))
        P = [(0.222 * s_, 0.010 + 0.255 * c_, z0 + 0.16), (0.268 * s_, 0.018 + 0.300 * c_, z0 - l * 0.35), (0.262 * s_, 0.012 + 0.335 * c_, z0 - l)]
        lk = S.strand(P, 0.060, 0.022, 4, side=(c_, -s_, 0), n=4, bone="head")
        t = np.clip((5.10 - lk.v[:, 2]) / 1.4, 0, 1)
        lk.w = hw(np.full(len(t), (a + 141) / 283.0, np.float32), 0.26 + 0.74 * t)
        add("hair", lk)
    # ---- ผ้าขาดพันเอว
    wr = S.Sculpt(5, voxel=0.026, adapt=0.35)
    wr.add(S.torus((0, 0.02, 2.665), 0.205, 0.062, (6, 4, 0)), 0.03, "hips")
    wr.add(S.torus((0, 0.02, 2.585), 0.215, 0.050, (-7, -5, 0)), 0.03, "hips")
    wr.add(S.ell((0.11, -0.215, 2.640), (0.085, 0.060, 0.070)), 0.03, "hips")
    clay("rag", wr, 190, field=False)
    for sy, ch, spec in ((-1, ["ragF1", "ragF2"], ((-0.20, 0.72), (-0.11, 1.12), (-0.02, 0.94), (0.075, 1.24), (0.17, 0.70))), (1, ["ragB1", "ragB2"], ((0.215, 0.80), (0.12, 1.22), (0.02, 1.34), (-0.085, 1.06), (-0.20, 0.86)))):
        ry = [[(x, 0.02 + sy * (0.215 - 0.30 * x * x), 2.64), (x * 1.18, 0.02 + sy * 0.265, 2.64 - l * 0.5), (x * 1.30, 0.02 + sy * 0.300, 2.64 - l)] for x, l in spec]
        add("rag", T.fin(ry, 5, 0.026, (0.18, 0.40, 0.24, 0.42), 5, col=(0.5, 1.0), w=lambda u, v, c=ch: T.chain_w(["hips"] + c, v), root=0.6, fade=lambda x: 1.0 - 0.25 * x))
    # ---- ปะการังขึ้นบ่าซ้าย + เพรียงประปราย
    for i, (p, d, sz) in enumerate((((0.40, 0.10, 3.90), (0.35, 0.40, 1.0), 0.50), ((0.22, 0.20, 3.86), (-0.10, 0.65, 0.9), 0.36), ((0.50, 0.06, 3.80), (1.0, 0.25, 0.45), 0.34))):
        add("coral", coral(add, p, d, sz, 5 + i), bone="shoulder.L" if i != 1 else "chest")
    for i, (p, d, bn) in enumerate((((0.30, 0.9, 3.55), (0, -1, 0), None), ((-0.26, 0.9, 3.76), (0, -1, 0), None), ((-0.14, 0.9, 3.40), (0, -1, 0), None), ((0.13, 0.9, 3.62), (0, -1, 0), None), ((-0.9, 0.05, 1.20), (1, 0, 0), None), ((0.9, 0.06, 1.62), (-1, 0, 0), None), ((0.9, 0.05, 0.62), (-1, 0, 0), None))):
        q = np.array(T.land(b, p, d))
        r = 0.050 - 0.004 * (i % 3)
        add("coral", T.lathe([(r, -0.02), (r * 0.62, 0.045), (r * 0.30, 0.030)], 7, 6, tuple(q), axis=tuple(-A._n(d)), fslots=[7, 2]), auto=True)
    print("ชิ้นส่วน", cnt, "รวม", sum(cnt.values()))
    return m


def fingers(l=(8, 10), r=(8, 10), th=(6, 6)):
    """งอนิ้ว l/r = (โคน, ปลาย) องศา บวก = งอเข้าฝ่ามือ"""
    o = {}
    for sd, (a, b), t, x in ((".L", l, th[0], -1), (".R", r, th[1], 1)):
        for f, k in (("fgA", 1.0), ("fgB", 1.12)):
            o[f"@{f}1{sd}"], o[f"@{f}2{sd}"] = (0, 0, x * a * k), (0, 0, x * b * k)
        o["@thumb" + sd] = (0, 0, x * t)
    return o


def neck(a, b, yaw=0.0, roll=0.0):
    return {"@neck2": (yaw, a, roll), "@neck3": (yaw, b, roll)}


def animate(g):
    K, mg = A.K, A.merge
    n = lambda *v: tuple(x * U for x in v)                                 # เมตร -> หน่วยท่า
    P = lambda base=None, **k: g.pose(base, **{a: (n(*v) if a in ("RH", "LH", "hip", "rf", "lf") else v) for a, v in k.items()})
    for sd in ("L", "R"):
        g.solid("upperarm." + sd, "forearm." + sd, 0.09).solid("thigh." + sd, "shin." + sd, 0.13).solid("shin." + sd, "foot." + sd, 0.09)
        for f, ph in (("fgA", 0.0), ("fgB", 0.9)):
            g.hang([f"{f}1.{sd}", f"{f}2.{sd}"], stiff=(300, 190), hang=0, damp=(17, 12), drift=(0.10, 0.35), phase=ph + (1.4 if sd == "L" else 0), rad=0.02, limit=(16, 24))
    g.solid("spine", "neck", 0.25).solid("chest", "chest", 0.15, pa=(-0.42, 0.04, 3.80), pb=(0.42, 0.04, 3.80)).solid("hips", "spine", 0.19)
    for i, k in enumerate("RCL"):
        g.hang(CH[k], stiff=(26, 9), hang=(78, 60), damp=(7.0, 4.6), drift=(0.12, 0.60), phase=0.8 * i, rad=0.05, limit=(50, 26))
    k0 = len(g.dyn) - 3
    g.tie(k0, k0 + 1, 1.08).tie(k0 + 1, k0 + 2, 1.08)
    g.hang(["ragF1", "ragF2"], stiff=(18, 10), hang=(30, 28), damp=(6, 5), drift=(0.06, 0.24), phase=2.2, rad=0.04, limit=(75, 50))
    g.hang(["ragB1", "ragB2"], stiff=(18, 10), hang=(30, 28), damp=(6, 5), drift=(0.06, 0.26), phase=3.4, rad=0.04, limit=(75, 50))
    NK = neck(14, 20)
    # หลังค่อมเป็นเครื่องหมายคำถาม มือห้อยเกือบระพื้น
    B = P(hip=(0.02, -0.16, -0.26), hrot=(6, 13, 2), chest=(-6, 27, -3), head=(2, -20, 5), rf=(0.27, -0.10, 0), lf=(-0.25, 0.18, 0), rfr=(-16, 0), lfr=(9, 0), rk=(0.25, 1, 0), lk=(-0.25, 1, 0),
          RH=(0.66, 0.62, 1.24), LH=(-0.70, 0.84, 1.36), RW=(-0.25, 1, 0), LW=(0.25, 1, 0), RA=(0.05, 0.10, -1), LA=(-0.05, 0.16, -1), re=(0.8, -0.7, -0.1), le=(-0.8, -0.7, -0.1))

    def idle(p):
        s, c = math.sin(2 * math.pi * p), math.cos(2 * math.pi * p)
        lag = lambda q: math.sin(2 * math.pi * (p - q))
        d = dict(B)
        d["hip"] = tuple(np.asarray(B["hip"]) + (0.016 * s, 0, -0.008 - 0.008 * c))
        d["hrot"] = (6, 13, 2 + 1.4 * s)
        d["chest"] = (-6 + 1.6 * s, 27 - 2.2 * c, -3 + 1.8 * lag(0.10))
        d["head"] = (2 + 5 * lag(0.25), -20 + 2.0 * c, 5 + 5 * lag(0.30))
        d["rh"] = tuple(np.asarray(B["rh"]) + (0.012 * lag(0.12), 0.016 * lag(0.2), 0.010 * c))
        d["lh"] = tuple(np.asarray(B["lh"]) + (0.014 * lag(0.15), 0.014 * lag(0.3), 0.012 * c))
        d["fk"] = {**neck(14 + 3 * lag(0.12), 20 + 4 * lag(0.2), 3 * lag(0.2), 2.5 * lag(0.25)), **fingers((9 + 6 * lag(0.1), 12 + 7 * lag(0.25)), (8 + 6 * lag(0.45), 10 + 7 * lag(0.6)))}
        return d

    g.func("idle", 2.8, idle)

    # ---- เดินก้าวยาวช้า แขนแกว่งเหมือนลูกตุ้ม คอโยนตามจังหวะ
    def walk(p, d):
        c, q = math.cos(2 * math.pi * p), math.cos(2 * math.pi * (p - 0.10))
        d["rh"] = (B["rh"][0], B["rh"][1] - 0.02 - 0.20 * q, B["rh"][2] + 0.02 + 0.05 * abs(q))
        d["lh"] = (B["lh"][0], B["lh"][1] - 0.06 + 0.20 * q, B["lh"][2] + 0.01 + 0.05 * abs(q))
        d["ra"], d["la"] = (0.05, 0.25 - 0.45 * math.cos(2 * math.pi * (p - 0.2)), -1), (-0.05, 0.25 + 0.45 * math.cos(2 * math.pi * (p - 0.2)), -1)
        e = math.sin(4 * math.pi * p - 1.6)
        d["fk"] = {**neck(14 + 5 * e, 20 + 7 * math.sin(4 * math.pi * p - 2.3), 3 * c, 3 * c), **fingers((12, 16), (12, 16))}
        return d

    g.wind = (0, 0.9, 0)
    T.march(g, "move", 1.30, mg(B, hip=(0, B["hip"][1], B["hip"][2]), head=(0, -8, 0)), stride=0.72, lift=0.15, duty=0.60, lean=15, bob=0.030, sway=0.030, twist=8, roll=3, width=0.092, toe=34, over=walk, sink=0.02)

    # ---- attack1 ตบพื้น: เหยียดตัวเต็มความสูง ชูฝ่ามือใบลาน ค้าง แล้วฟาดลงแบน
    a0 = P(B, hip=(0.04, -0.22, -0.20), hrot=(-6, 2, 3), chest=(-14, 4, 6), head=(10, -2, -4), RH=(0.95, 0.10, 3.90), RW=(-0.9, 0.3, 0.1), RA=(0.25, 0.20, 1), re=(0.9, -0.5, 0.0), LH=(-0.80, 1.05, 1.95), rf=(0.30, -0.42, 0), rfr=(-24, 0), lf=(-0.25, 0.34, 0))
    a1 = P(B, hip=(0.05, -0.28, -0.12), hrot=(-12, -6, 4), chest=(-24, -12, 10), head=(24, 12, -8), RH=(0.78, -0.42, 5.72), RW=(-1, 0.0, 0.1), RA=(0.05, -0.55, 1), re=(0.9, -0.3, 0.1), LH=(-0.86, 1.25, 2.55), LW=(0.4, 0.4, 0.9), LA=(-0.1, 0.9, -0.3), rf=(0.30, -0.46, 0), rfr=(-26, 0), lf=(-0.25, 0.38, 0))
    a2 = P(a1, hip=(0.05, -0.32, -0.09), hrot=(-13, -8, 4), chest=(-26, -15, 11), head=(26, 16, -9), RH=(0.74, -0.58, 5.80), RA=(0.02, -0.75, 1))
    hit = P(B, hip=(0.0, 0.42, -0.92), hrot=(10, 38, -2), chest=(18, 36, -6), head=(-14, -52, 4), RH=(0.10, 2.62, 0.30), RW=(-1, 0.05, 0.0), RA=(0.04, 1, -0.10), re=(0.9, -0.2, 0.5), LH=(-1.05, -0.10, 1.75), LW=(0.3, 0.6, 0.5), LA=(-0.8, -0.7, -0.2),
            rf=(0.30, -0.50, 0), rfr=(-20, 30), lf=(-0.27, 0.62, 0), lfr=(4, 0))
    reb = P(hit, hip=(0.0, 0.44, -0.98), hrot=(12, 40, -2), chest=(20, 38, -6), RH=(0.10, 2.62, 0.24), RA=(0.04, 1, 0.02), LH=(-1.10, -0.20, 2.0))
    drg = P(B, hip=(0.0, 0.22, -0.62), hrot=(6, 27, 0), chest=(8, 34, -2), head=(-6, -36, 4), RH=(0.36, 1.95, 0.62), RW=(-0.8, 0.5, 0.1), RA=(0.05, 0.6, -0.8), LH=(-0.86, 0.45, 1.45), rf=(0.29, -0.34, 0), rfr=(-20, 14), lf=(-0.26, 0.46, 0))
    g.clip("attack1", [K(0, base=B, fk={**NK, **fingers()}), K(0.36, "io", base=a0, fk={**neck(4, 6), **fingers((14, 14), (2, 2))}), K(0.66, "io", base=a1, fk={**neck(-4, -2), **fingers((20, 20), (-14, -10), (6, -8))}),
                       K(0.90, "lin", base=a2, fk={**neck(-6, -4), **fingers((22, 22), (-18, -14), (6, -10))}), K(1.02, "in", base=hit, fk={**neck(16, 12), **fingers((-8, -6), (-4, -8), (0, -6))}),
                       K(1.09, "out", base=reb, fk={**neck(22, 20), **fingers((-10, -8), (-12, -12), (0, -14))}), K(1.36, "io", base=hit, fk={**neck(12, 14), **fingers((4, 6), (0, 4))}), K(1.66, "io", base=drg, fk={**neck(10, 16), **fingers((10, 12), (26, 34), (6, 20))}),
                       K(2.10, "io", base=B, fk={**NK, **fingers()})])

    # ---- attack2 กวาดแขน: บิดตัวเก็บแขนไว้หลัง แล้วกวาดเฉียดพื้นขวาไปซ้าย
    c1 = P(B, hip=(0.08, -0.12, -0.52), hrot=(-26, 12, 4), chest=(-40, 18, 10), head=(56, -14, -8), RH=(2.00, -1.05, 1.95), RW=(0.1, 0.25, 1), RA=(0.75, -0.75, 0.05), re=(0.3, -0.9, 0.5), LH=(-0.10, 1.75, 1.95), LW=(0.2, 0.3, 1), LA=(0.75, 0.75, -0.1), rf=(0.36, -0.40, 0), rfr=(-42, 0), lf=(-0.30, 0.36, 0), lfr=(2, 0))
    c2 = P(c1, hip=(0.10, -0.16, -0.60), hrot=(-32, 12, 5), chest=(-48, 18, 12), head=(66, -14, -9), RH=(1.80, -1.45, 2.05), RA=(0.55, -0.9, 0.1))
    s1 = P(B, hip=(0.02, 0.16, -0.70), hrot=(-2, 22, 0), chest=(0, 26, 2), head=(4, -30, 0), RH=(1.42, 1.75, 0.95), RW=(-0.05, 0.10, 1), RA=(0.62, 0.8, 0.0), re=(0.7, -0.3, 0.6), LH=(-1.0, 1.0, 1.9), rf=(0.36, -0.36, 0), rfr=(-26, 18), lf=(-0.30, 0.42, 0), lfr=(6, 0))
    s2 = P(B, hip=(-0.06, 0.22, -0.68), hrot=(28, 18, -4), chest=(38, 24, -8), head=(-48, -26, 4), RH=(-0.75, 2.10, 0.98), RW=(0.0, 0.1, 1), RA=(-0.62, 0.8, 0.0), re=(0.6, 0.3, 0.7), LH=(-1.5, -0.45, 2.2), LW=(0.2, 0.4, 0.9), LA=(-0.8, -0.6, 0), rf=(0.35, -0.20, 0), rfr=(-6, 26), lf=(-0.30, 0.40, 0), lfr=(18, 0))
    s3 = P(B, hip=(-0.10, 0.16, -0.58), hrot=(40, 14, -5), chest=(50, 18, -12), head=(-64, -18, 8), RH=(-1.72, 1.00, 1.36), RW=(0.1, 0.15, 1), RA=(-0.95, -0.15, 0.1), re=(0.2, 0.9, 0.5), LH=(-1.35, -1.05, 2.35), LW=(0.2, 0.4, 0.9), LA=(-0.5, -0.9, 0), rf=(0.34, -0.14, 0), rfr=(6, 30), lf=(-0.30, 0.36, 0), lfr=(28, 0))
    r2 = P(B, hip=(0.0, 0.0, -0.40), hrot=(18, 14, 0), chest=(16, 26, -3), head=(-22, -20, 4), RH=(0.15, 1.45, 1.35), RW=(-0.5, 0.8, 0.3), RA=(-0.2, 0.5, -0.8), LH=(-0.95, 0.35, 1.5), rf=(0.30, -0.10, 0.10), rfr=(-6, 12), lf=(-0.27, 0.26, 0))
    g.clip("attack2", [K(0, base=B, fk={**NK, **fingers()}), K(0.42, "io", base=c1, fk={**neck(8, 10, 8), **fingers((16, 18), (18, 22))}), K(0.80, "lin", base=c2, fk={**neck(8, 10, 10), **fingers((18, 20), (30, 34))}),
                       K(0.90, "in", base=s1, fk={**neck(12, 14, -4), **fingers((8, 8), (4, 0))}), K(0.98, "lin", base=s2, fk={**neck(14, 16, -10), **fingers((-4, -6), (-6, -10))}), K(1.14, "out", base=s3, fk={**neck(12, 14, -14), **fingers((-6, -6), (4, 8))}),
                       K(1.28, "io", base=mg(s3, chest=(47, 18, -10)), fk={**neck(12, 14, -10), **fingers((4, 6), (14, 18))}), K(1.62, "io", base=r2, fk={**neck(14, 18, -3), **fingers((8, 10), (18, 22))}), K(2.00, "io", base=B, fk={**NK, **fingers()})])

    # ---- attack3 หวีด: สูดจนยืดสูงเสียดฟ้า ค้าง แล้วพุ่งคอหวีดผ่านรูเข็ม ผมปลิว ตัวสั่น
    h1 = P(B, hip=(0, -0.14, -0.08), hrot=(0, 0, 0), chest=(0, -6, 0), head=(0, -6, 0), RH=(1.55, 0.35, 2.35), LH=(-1.55, 0.35, 2.35), RW=(-0.2, 1, 0.2), LW=(0.2, 1, 0.2), RA=(0.5, 0.2, -0.9), LA=(-0.5, 0.2, -0.9), rf=(0.30, -0.12, 0), lf=(-0.30, 0.14, 0), rfr=(-14, 0), lfr=(14, 0))
    h2 = P(h1, hip=(0, -0.22, -0.02), hrot=(0, -6, 0), chest=(0, -20, 0), head=(0, -4, 0), RH=(2.42, -0.30, 4.50), LH=(-2.42, -0.30, 4.50), RW=(-0.3, 0.7, 0.6), LW=(0.3, 0.7, 0.6), RA=(1, 0.0, 0.55), LA=(-1, 0.0, 0.55), re=(0.5, -0.8, -0.3), le=(-0.5, -0.8, -0.3))
    h3 = P(h2, hip=(0, -0.25, 0.0), chest=(0, -23, 0), RH=(2.32, -0.55, 5.02), LH=(-2.32, -0.55, 5.02), RA=(0.8, -0.25, 0.9), LA=(-0.8, -0.25, 0.9))
    y1 = P(B, hip=(0, 0.16, -0.50), hrot=(0, 22, 0), chest=(0, 32, 0), head=(0, -40, 0), RH=(2.05, -0.55, 1.95), LH=(-2.05, -0.55, 1.95), RW=(0.1, 0.7, 0.7), LW=(-0.1, 0.7, 0.7), RA=(0.85, -0.55, -0.05), LA=(-0.85, -0.55, -0.05), re=(0.4, -0.4, 0.9), le=(-0.4, -0.4, 0.9), rf=(0.32, -0.30, 0), lf=(-0.32, 0.40, 0), rfr=(-16, 6), lfr=(12, 0))
    ks = [K(0, base=B, fk={**NK, **fingers()}), K(0.40, "io", base=h1, fk={**neck(2, 0), **fingers((20, 26), (20, 26))}), K(0.72, "io", base=h2, fk={**neck(-8, -10), **fingers((4, 6), (4, 6))}),
          K(0.92, "lin", base=h3, fk={**neck(-10, -14), **fingers((-6, -6), (-6, -6))}), K(1.02, "in", base=y1, fk={**neck(22, 14), **fingers((-14, -12), (-14, -12), (-10, -10))})]
    for i in range(9):                                       # สั่นถี่ ค่อย ๆ เบาลง
        q, sg = 1 - i / 9, 1 if i % 2 else -1
        ks.append(K(1.02 + 0.0667 * (i + 1), "lin", base=mg(y1, head=(5 * sg * q, -40 + 3 * q, 7 * sg * q), chest=(-2.0 * sg * q, 32 + 2 * q, 1.5 * sg * q)), fk={**neck(24 + 3 * q, 16 + 3 * sg * q, 4 * sg * q), **fingers((-14 + 5 * sg * q, -12), (-14 - 5 * sg * q, -12), (-10, -10))}))
    ks += [K(1.90, "io", base=P(B, hip=(0, -0.02, -0.40), chest=(-3, 34, -2), head=(2, -14, 4)), fk={**neck(18, 26), **fingers((14, 18), (14, 18))}), K(2.30, "io", base=B, fk={**NK, **fingers()})]
    g.gust = lambda t: (0, 9.0, 19.0) if 1.0 < t < 1.58 else (0, 0, 0)          # ผมลอยขึ้นเหมือนอยู่ใต้น้ำ
    g.clip("attack3", ks)

    g.clip("hit", [K(0, base=B, fk={**NK, **fingers()}), K(0.08, "out", base=P(B, hip=(-0.03, -0.32, -0.30), hrot=(2, 2, -3), chest=(-14, 8, 7), head=(-10, 4, -10), RH=(0.86, 0.45, 1.65), LH=(-1.0, 0.80, 1.85)), fk={**neck(-6, -14, 8), **fingers((-6, -6), (-6, -6))}), K(0.40, "io", base=B, fk={**NK, **fingers()})])

    # ---- ตาย: ชะงัก เข่าทรุดทีละข้าง แล้วล้มเหมือนต้นตาลหัก คอกับมือฟาดพื้นตามหลัง
    d1 = P(B, hip=(0, -0.26, -0.16), hrot=(4, -4, 3), chest=(-8, -8, 6), head=(-6, 10, -10), RH=(1.05, 0.30, 2.5), LH=(-1.10, 0.35, 2.7), RA=(0.4, 0.4, 0.8), LA=(-0.4, 0.4, 0.8))
    d2 = P(B, hip=(0.03, -0.10, -1.30), hrot=(6, 6, 4), chest=(-4, 16, 6), head=(4, 6, 12), RH=(0.98, 0.42, 1.00), LH=(-0.98, 0.47, 0.98), RW=(-0.7, 0.7, 0.1), LW=(0.7, 0.7, 0.1), RA=(0.25, 0.55, -0.80), LA=(-0.25, 0.55, -0.80), rf=(0.30, 0.30, 0), rfr=(-14, 0), lf=(-0.28, -0.85, 0), lfr=(4, 66), lk=(-0.15, 1, -0.35))
    d3 = P(d2, hip=(0.03, -0.06, -1.36), hrot=(6, 12, 5), chest=(-2, 30, 8), head=(6, 18, 16), RH=(0.94, 0.72, 0.50), LH=(-0.96, 0.76, 0.50), RW=(-0.9, 0.35, 0.0), LW=(0.9, 0.35, 0.0), RA=(0.30, 0.95, -0.22), LA=(-0.30, 0.95, -0.22))
    d4 = P(B, hip=(0.0, 0.10, -2.38), hrot=(8, 84, -4), chest=(6, 4, -5), head=(26, -14, 10), RH=(1.20, 2.55, 0.12), LH=(-1.25, 1.75, 0.12), RW=(-1, 0.3, 0), LW=(1, 0.3, 0), RA=(0.3, 1, 0), LA=(-0.6, 0.8, 0), re=(1, -0.2, 0.3), le=(-1, -0.2, 0.3), rf=(0.34, -2.20, 0.03), rfr=(-16, 158), lf=(-0.42, -2.12, 0.03), lfr=(24, 154), rk=(0.9, 0.1, -0.3), lk=(-0.9, 0.1, -0.3))
    g.floor = 0.02
    g.limp = lambda t: 1.0 if t < 1.1 else max(0.10, 1 - (t - 1.1) / 0.25)
    g.clip("death", [K(0, base=B, fk={**NK, **fingers()}), K(0.18, "out", base=d1, fk={**neck(-10, -16), **fingers((-8, -8), (-8, -8))}), K(0.62, "in", base=d2, fk={**neck(6, 10), **fingers((10, 12), (10, 12))}), K(0.92, "io", base=d3, fk={**neck(16, 24), **fingers((6, 8), (6, 8))}),
                     K(1.28, "in", base=d4, fk={**neck(-10, -8), **fingers((-4, -4), (-4, -4))}), K(1.36, "out", base=mg(d4, hip=n(0, 0.10, -2.33), chest=(6, 0, -5)), fk=neck(-14, -14)), K(1.46, "in", base=d4, fk={**neck(0, 4), **fingers((2, 4), (2, 4))}), K(1.85, "lin", base=d4, fk={**neck(1, 5), **fingers((8, 10), (8, 10))})])

    # ---- เกิด: ฝ่ามือสองข้างโผล่มาจับพื้น แล้วดึงร่างยาวขึ้นจนสุดความสูง
    def under(z, hand, **k):
        q = dict(hip=(0, -0.10, -0.80 - z), hrot=(0, 30, 0), chest=(0, 38, 0), head=(0, -20, 0), rf=(0.30, 0.0, -z), lf=(-0.28, 0.12, -z), RW=(-1, 0.2, 0), LW=(1, 0.2, 0), RA=(0.25, 1, 0.0), LA=(-0.25, 1, 0.0), re=(1, -0.3, 0.5), le=(-1, -0.3, 0.5), RH=(0.95, 1.45, hand), LH=(-0.98, 1.35, hand))
        q.update(k)
        return P(B, **q)

    g.floor = None
    g.clip("spawn", [K(0, base=under(3.6, -1.75), fk={**neck(-10, -10), **fingers((20, 24), (20, 24))}), K(0.20, "out", base=under(2.7, 0.95, RA=(0.2, 0.5, 0.9), LA=(-0.2, 0.5, 0.9)), fk=fingers((-10, -10), (-10, -10))), K(0.32, "in", base=under(2.55, 0.26), fk=fingers((-6, -8), (-6, -8))),
                     K(0.46, "lin", base=under(2.45, 0.26), fk={**neck(0, 0), **fingers((10, 16), (10, 16))}), K(0.86, "io", base=under(0.0, 0.26), fk={**neck(18, 24), **fingers((6, 10), (6, 10))}),
                     K(1.18, "io", base=P(h1, chest=(0, -4, 0), RH=(1.05, 0.55, 1.85), LH=(-1.10, 0.60, 1.95)), fk={**neck(-4, -6), **fingers((16, 20), (16, 20))}), K(1.50, "io", base=B, fk={**NK, **fingers()})])


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = build_mesh()
    ob = m.build(rig)
    g = T.Giant(rig, toe=0.55, heel=0.10)
    animate(g)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=4.9, radius=0.85, eye=4.3, walkSpeed=round(0.72 * g.scale / (0.60 * 1.30), 2), attacks=dict(
        attack1=dict(dur=2.10, hit=[1.02], shape="slam", fwd=3.3, range=1.9),
        attack2=dict(dur=2.00, hit=[0.94], shape="arc", range=4.4, arc=190),
        attack3=dict(dur=2.30, hit=[1.04, 1.32], shape="circle", range=7.0))))
    print(NAME, "tris", ob["tris"], "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


if __name__ == "__main__":
    build()
