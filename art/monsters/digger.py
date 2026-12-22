"""คนขุดไร้หน้า (แรงค์ C) - คนงานกะดึกที่ไม่เคยขึ้นมา หายใจผ่านถังเก่าจนลืมไปแล้วว่ามีหน้า
แขนซ้ายกลายเป็นผลึกไปทั้งแขน ใช้ก้านสว่านเป็นไม้เท้า เคาะพื้นเรียกผลึกและต่อชิ้นส่วนให้พวกพ้อง"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim as A  # noqa: E402
import golem as G  # noqa: E402  (ตัวช่วยงานผิวแข็งของเกต C)
import humanoid as HU  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

F = np.float32
NAME = "digger"
PAL = {0: "#5e4b45", 1: "#46383a", 2: "#241c22", 3: "#86684a", 4: "#a5853c", 5: "#1b161c", 6: "#2f2a33", 7: "#8d7d72", 8: "#544f5e", 9: "#3a3038",
       20: "#878392", 21: "#5f4292", 22: "#8a5136", 24: "#c77dff", 25: "#9350f2", 26: "#ecd0ff", 27: "#6430c4"}

BONES = HU.human_bones(1.86, shoulder=0.165, hip=0.088, arm=1.04, leg=0.86, extra=False)
_v = lambda n, i: np.array(BONES[n][i], float)
# แขนซ้ายผลึก ยาวและใหญ่กว่าแขนขวา
_u, _f = _v("upperarm.L", 1), _v("forearm.L", 1)
_w = _f + (_v("hand.L", 1) - _f) * 1.30
_d = _v("hand.L", 2) - _v("hand.L", 1)
BONES["forearm.L"] = ("upperarm.L", tuple(_f), tuple(_w))
BONES["hand.L"] = ("forearm.L", tuple(_w), tuple(_w + _d * 1.2))
BONES["grip.L"] = ("hand.L", tuple(_w + _d * 0.6), tuple(_w + _d * 0.6 + (0, -0.12, 0)))
BONES["claw.L"] = ("hand.L", tuple(_w + _d * 0.7), tuple(_w + _d * 2.6))
_z = _v("hips", 1)[2]
BONES["coat1"] = ("hips", (0, 0.15, _z - 0.04), (0, 0.20, _z - 0.26))
BONES["coat2"] = ("coat1", (0, 0.20, _z - 0.26), (0, 0.24, _z - 0.48))
BONES["flap.L"] = ("hips", (0.10, -0.12, _z - 0.04), (0.13, -0.17, _z - 0.40))
BONES["flap.R"] = ("hips", (-0.10, -0.12, _z - 0.04), (-0.13, -0.17, _z - 0.40))
BONES["lens"] = ("head", tuple(_v("head", 1) + (0, -0.16, 0.115)), tuple(_v("head", 1) + (0, -0.26, 0.115)))
BONES["orb"] = ("grip.R", tuple(_v("grip.R", 1) + (0, -0.93, 0)), tuple(_v("grip.R", 1) + (0, -1.15, 0)))   # ผลึกหัวไม้เท้า
STAFF = 0.90                                                                  # ความยาวไม้เท้าใต้มือ


def geometry(m):
    h = {n: np.array(b[1], float) for n, b in BONES.items()}
    z, c, sp, hp = h["head"][2], h["chest"][2], h["spine"][2], h["hips"][2]
    sx = h["upperarm.L"][0]
    st = lambda a, b, x: float(np.clip((x - a) / (b - a), 0, 1)) ** 2 * (3 - 2 * float(np.clip((x - a) / (b - a), 0, 1)))
    tear = lambda k, s=1.0: (lambda t: s * (0.034 * math.sin(4 * t + k) + 0.030 * math.sin(9 * t + 2.3 * k) + 0.020 * math.sin(17 * t + k)))
    fold = lambda a, n=7, k=0.0: (lambda t: 1 + a * math.sin(n * t + k))

    def cloth(ch, cape=False):
        """น้ำหนักกระดูกของผ้าคลุมตามตำแหน่งจริง: บนตามอก ล่างหลังตามชายผ้า ล่างหน้าแยกซ้ายขวา"""
        W = {b: np.zeros(len(ch.v), F) for b in ("chest", "spine", "hips", "coat1", "coat2", "flap.L", "flap.R", "upperarm.L", "upperarm.R")}
        for i, (x, y, q) in enumerate(ch.v):
            if cape:
                a = 0.42 * st(sx * 0.75, sx * 1.35, abs(x))
                W["upperarm.L" if x > 0 else "upperarm.R"][i], W["chest"][i] = a, 1 - a
                continue
            up, mid = st(sp - 0.02, c + 0.10, q), st(hp - 0.06, sp + 0.04, q)
            W["chest"][i], W["spine"][i] = up, (1 - up) * mid
            r = (1 - up) * (1 - mid)
            low = st(hp - 0.02, hp - 0.24, q)
            b = st(-0.05, 0.07, y)
            l2 = st(hp - 0.22, hp - 0.44, q)
            W["hips"][i] = r * (1 - low)
            W["coat1"][i], W["coat2"][i] = r * low * b * (1 - l2), r * low * b * l2
            s = st(-0.06, 0.06, x)
            W["flap.L"][i], W["flap.R"][i] = r * low * (1 - b) * s, r * low * (1 - b) * (1 - s)
        ch.w = {b: w for b, w in W.items() if w.max() > 0.01}
        return ch

    # ---- เงาอมของลำตัว (ก้อนตัวแทน)
    m.proxy.add(S.ell((0, 0.01, c + 0.02), (0.17, 0.13, 0.24)), 0.0).add(S.ell((0, 0.01, hp - 0.08), (0.17, 0.14, 0.24)), 0.05).add(S.ell((0, 0.0, z + 0.08), (0.12, 0.13, 0.13)), 0.0)
    # ---- ตัวในมืด กันมองทะลุผ้า + ขา รองเท้า
    m.add(S.loft([dict(c=(0, 0.0, hp - 0.13), r=(0.115, 0.090)), dict(c=(0, 0.0, hp + 0.06), r=(0.150, 0.115))], 6, 8), "hips")
    for s, x in ((".L", 1), (".R", -1)):
        R, t = G.frame(BONES, "thigh" + s)
        L = np.linalg.norm(h["shin" + s] - h["thigh" + s])
        m.add(S.lathe([(0.075, -0.02), (0.085, 0.12), (0.062, L)], 6, 7).xform(R, t), "thigh" + s)
        R, t = G.frame(BONES, "shin" + s)
        L = np.linalg.norm(h["foot" + s] - h["shin" + s])
        m.add(S.lathe([(0.058, -0.03), (0.070, 0.09), (0.052, L * 0.30), (0.071, L * 0.36), (0.050, L * 0.44), (0.052, L * 0.62), (0.077, L * 0.70), (0.066, L + 0.02)], 7, 7, fslots=[6, 7, 7, 9, 7, 9, 9]).xform(R, t), "shin" + s)
        f = h["foot" + s]
        m.add(G.block((0.068, 0.150, 0.053), 9, 5 + x, 0.022, raw=8, raws=0.3, taper=(0.86, 0.70)).xform(S.rot_xyz((0, 0, 5 * x)), (f[0] + 0.006 * x, f[1] - 0.070, 0.053)), "foot" + s)
    # ---- ผ้าคลุมยาวหนา ชายขาดรุ่ย
    m.add(cloth(S.loft([dict(c=(0, 0.018, hp - 0.05), r=(0.232, 0.190)), dict(c=(0, 0.010, sp + 0.02), r=(0.215, 0.172)), dict(c=(0, 0.012, c + 0.10), r=(0.205, 0.155)), dict(c=(0, 0.012, c + 0.215), r=(0.125, 0.105))], 1, 16, angle=38)))
    rag = lambda t: -0.055 * abs(math.sin(2.5 * t + 0.9)) + 0.075 * max(0, math.sin(5 * t + 0.4)) ** 5 + 0.030 * math.sin(11 * t + 1.7) + 0.12 * math.exp(-((t - 1.95) / 0.13) ** 2)
    SK, n = (-60, 240), 22
    skirt = S.loft([dict(c=(0, 0.052, hp - 0.47), r=(0.352, 0.312), wob=fold(0.13, 6, 0.7), zwob=rag), dict(c=(0, 0.036, hp - 0.29), r=(0.308, 0.268), wob=fold(0.095, 6, 0.5)), dict(c=(0, 0.018, hp - 0.10), r=(0.264, 0.224), wob=fold(0.05, 6, 0.3)), dict(c=(0, 0.012, sp + 0.01), r=(0.228, 0.184))], 1, n, arc=SK, thick=0.014, angle=38)
    g = skirt.v[:4 * (n + 1)].reshape(4, n + 1, 3).copy()                                       # ตารางจุดผิวนอก ใช้วางแถบกับผ้าปะให้แนบรอยพับ
    m.add(cloth(skirt))

    def on(cells, z0, z1, slot, off=0.007):
        """แผ่นบาง ๆ แนบผิวกระโปรง ช่องมุม cells ช่วงสูง z0..z1 (0 = ชาย 3 = เอว)"""
        at = lambda q, i: g[int(min(q, 2.999))][i] * (1 - (q - int(min(q, 2.999)))) + g[int(min(q, 2.999)) + 1][i] * (q - int(min(q, 2.999)))
        V, fc = [], []
        for i in cells:
            q = np.array([at(z0, i), at(z0, i + 1), at(z1, i + 1), at(z1, i)], float)
            nr = np.cross(q[1] - q[0], q[3] - q[0])
            V += list(q + nr / np.linalg.norm(nr) * off)
            fc.append(tuple(range(len(V) - 4, len(V))))
        return cloth(S.Chunk(np.array(V, F), fc, slot, None, 30))

    m.add(on([i for i in range(1, n - 1) if i not in (5, 14)], 0.80, 1.18, 4))                  # แถบสะท้อนแสงซีด หลุดเป็นช่วง
    m.add(on([7, 8], 1.52, 2.25, 3)).add(on([13], 1.45, 1.95, 9)).add(on([16, 17], 0.22, 0.62, 3))
    m.add(cloth(S.loft([dict(c=(0, 0.014, sp - 0.012), r=(0.244, 0.200)), dict(c=(0, 0.014, sp + 0.045), r=(0.238, 0.194))], 3, 12, angle=38)))                     # เข็มขัดหนัง
    m.add(S.bbox((0, -0.196, sp + 0.016), (0.036, 0.012, 0.036), 20), "spine")
    # ---- ผ้าคลุมไหล่ซ้อนชั้นบน
    m.add(cloth(S.loft([dict(c=(0, 0.020, c - 0.020), r=(0.296, 0.230), wob=fold(0.075, 5, 1.4), zwob=tear(2.1, 1.1)), dict(c=(0, 0.015, c + 0.15), r=(0.246, 0.182), wob=fold(0.03, 5, 1)), dict(c=(0, 0.010, c + 0.265), r=(0.115, 0.105))], 0, 20, thick=0.014, angle=38), True))
    # ---- ฮู้ดหนา หัวแหลมตกไปหลัง ขอบม้วน
    hood = S.Sculpt(0, voxel=0.0150, adapt=0.35, wsoft=0.03)
    hood.add(S.ell((0, 0.030, z + 0.110), (0.150, 0.160, 0.150)), 0.02, "head")
    hood.add(S.cone((0, 0.100, z + 0.185), (0.015, 0.250, z + 0.130), 0.090, 0.022), 0.07, "head")
    hood.add(S.torus((0, -0.080, z + 0.098), 0.122, 0.022, (78, 0, 0)), 0.02, "head")
    hood.add(S.ell((0, 0.015, z - 0.045), (0.185, 0.150, 0.070)), 0.06, "chest")
    hood.cut(S.ell((0, -0.030, z + 0.095), (0.112, 0.130, 0.118)), 0.01)
    hood.cut(S.ell((0, -0.150, z + 0.095), (0.108, 0.130, 0.108)), 0.012)
    m.sculpt(hood, tris=326, field=False)
    m.add(S.bbox((0, 0.02, z + 0.085), (0.090, 0.085, 0.100), 5), "head")
    # ---- หน้ากากกันฝุ่น เลนส์เดียว ไส้กรองคู่ ท่อย่น
    m.add(S.lathe([(0.088, 0.0), (0.086, 0.050), (0.068, 0.085), (0.0, 0.088)], 6, 9, (0, -0.055, z + 0.070), axis=(0, -1, 0.06)), "head")
    m.add(S.lathe([(0.050, 0.0), (0.078, 0.012), (0.078, 0.044), (0.062, 0.056), (0.058, 0.040)], 20, 10, (0, -0.112, z + 0.112), axis=(0, -1, 0.10)), "head")
    m.glow(S.lathe([(0.060, 0.026), (0.050, 0.052), (0.026, 0.068), (0.020, 0.0685)], 24, 10, (0, -0.112, z + 0.112), axis=(0, -1, 0.10), fslots=[25, 24, 26]), "lens")
    m.add(S.bbox((0, -0.176, z + 0.116), (0.007, 0.006, 0.060), 8, 0.0, (0, 32, 0)), "head")                       # ซี่กันกระแทกหน้าเลนส์
    m.add(S.lathe([(0.044, 0.0), (0.040, 0.040), (0.026, 0.052)], 8, 8, (0, -0.128, z + 0.020), axis=(0, -1, -0.45)), "head")
    for x in (1, -1):
        m.add(S.lathe([(0.030, -0.02), (0.046, 0.0), (0.048, 0.046), (0.036, 0.054), (0.034, 0.046)], 8, 7, (0.066 * x, -0.112, z + 0.022), axis=(0.80 * x, -0.62, -0.30), fslots=[6, 8, 20, 5]), "head")
    P = S.catmull([(0, -0.165, z + 0.002), (0.02, -0.235, z - 0.09), (-0.10, -0.225, c + 0.13), (-0.215, -0.10, c + 0.22), (-0.200, 0.09, c + 0.255), (-0.105, 0.215, c + 0.20)], 15)
    hose = S.pipe(P, [0.0225, 0.0155] * 7 + [0.0225], 6, 5, 15, angle=30)
    k = np.clip((np.repeat(np.arange(15), 5) - 1.5) / 4.8, 0, 1).astype(F)
    hose.w = {"head": 1 - k, "chest": k}
    m.add(hose)
    # ---- ถังอากาศเก่าบนหลัง เอียง มีแถบเตือน + สายรัด
    R = S.rot_xyz((8, -14, 0))
    m.add(S.lathe([(0.0, -0.215), (0.050, -0.205), (0.078, -0.170), (0.078, 0.120), (0.050, 0.165), (0.026, 0.175), (0.026, 0.205), (0.040, 0.212), (0.040, 0.240), (0.0, 0.242)], 20, 9, fslots=[20, 20, 20, 20, 20, 8, 22, 22, 22]).xform(R, (-0.055, 0.262, c + 0.035)), "chest")
    for zz, sl in ((-0.095, 4), (0.075, 3)):
        m.add(S.lathe([(0.085, zz - 0.022), (0.085, zz + 0.022)], sl, 9).xform(R, (-0.055, 0.262, c + 0.035)), "chest")
    m.add(S.pipe([(-0.17, -0.13, c + 0.23), (-0.185, 0.05, c + 0.262), (-0.13, 0.20, c + 0.13)], 0.017, 3, 4, 5), "chest")
    m.add(S.pipe([(0.15, -0.16, c + 0.18), (0.165, 0.05, c + 0.262), (0.02, 0.21, c + 0.13)], 0.017, 3, 4, 5), "chest")
    # ---- ของข้างเอว: ถุงแร่ สิ่ว
    m.add(S.bbox((-0.215, 0.045, hp - 0.045), (0.042, 0.066, 0.072), 3, 0.018, (0, 8, 0)), "hips")
    m.glow(G.crystal((-0.225, 0.03, hp + 0.02), (-0.3, -0.1, 1), 0.10, 0.026, 3, 5), "hips")
    m.add(S.pipe([(0.215, -0.02, sp + 0.03), (0.245, -0.03, hp - 0.16)], (0.013, 0.010), 20, 5), "hips")
    # ---- แขนขวาในแขนเสื้อ + ถุงมือกำไม้เท้า
    u, fo, ha = S.v3(h["upperarm.R"]), S.v3(h["forearm.R"]), S.v3(h["hand.R"])
    d1, d2 = S.norm(fo - u), S.norm(ha - fo)
    m.add(S.loft([dict(c=u - d1 * 0.03, r=0.082, dir=d1, bone="upperarm.R"), dict(c=u + d1 * 0.14, r=0.076, dir=d1, bone="upperarm.R"), dict(c=fo, r=0.074, dir=d1 + d2, bone={"upperarm.R": 0.5, "forearm.R": 0.5}), dict(c=fo + d2 * 0.15, r=0.086, dir=d2, bone="forearm.R", zwob=tear(0.4, 0.7))], 1, 9, thick=0.010, angle=45))
    m.add(S.loft([dict(c=fo + d2 * 0.08, r=0.044, dir=d2), dict(c=ha - d2 * 0.02, r=0.038, dir=d2)], 7, 8), "forearm.R")
    hd = S.Sculpt(6, voxel=0.0125, adapt=0.35)
    hd.add(S.ell(ha + d2 * 0.045, (0.038, 0.044, 0.050), (0, -45, 0)), 0.02, "hand.R").add(S.ell(ha + d2 * 0.082, (0.034, 0.046, 0.032), (0, -45, 0)), 0.012, "hand.R").add(S.cone(ha + d2 * 0.03 + S.v3((0, -0.03, 0)), ha + d2 * 0.07 + S.v3((0.018, -0.052, 0.004)), 0.017, 0.014), 0.01, "hand.R")
    m.sculpt(hd, tris=90, field=False)
    # ---- แขนซ้ายผลึก: แผ่นผลึกซ้อนกันเหมือนเกล็ด ยิ่งปลายยิ่งใหญ่
    u, fo, ha = h["upperarm.L"], h["forearm.L"], h["hand.L"]
    d1, d2 = np.array(S.norm(fo - u), float), np.array(S.norm(ha - fo), float)
    dk, dt = (21, 27, 21, 25, 27, 21), (25, 24, 27, 24, 25, 24)
    for i, (p, d, L, r) in enumerate(((u - d1 * 0.02, d1, 0.33, 0.066), (u + d1 * 0.04 + (0.03, 0.03, 0.02), d1 + (0.35, 0.25, 0.35), 0.21, 0.044), (u + d1 * 0.09 + (0, -0.04, 0), d1 + (0.05, -0.5, 0.1), 0.18, 0.038))):
        m.glow(G.crystal(p, d, L, r, 11 + i, 5, slots=dk, tips=dt), "upperarm.L")
    for i, (p, d, L, r) in enumerate(((fo - d2 * 0.05, d2, 0.46, 0.082), (fo + d2 * 0.06 + (0.05, 0.03, 0.02), d2 + (0.40, 0.35, 0.35), 0.30, 0.054), (fo + d2 * 0.02 + (0.0, 0.05, 0.0), d2 + (-0.1, 0.65, 0.30), 0.27, 0.048), (fo + d2 * 0.13 + (0.05, -0.04, 0.03), d2 + (0.45, -0.45, 0.30), 0.25, 0.045), (fo - d2 * 0.02 + (0.03, 0.02, 0.03), (0.75, 0.45, 0.75), 0.21, 0.040))):
        m.glow(G.crystal(p, d, L, r, 21 + i, 6 if i == 0 else 5, slots=dk, tips=dt), "forearm.L")
    m.glow(G.crystal(ha - d2 * 0.03, d2, 0.20, 0.070, 31, 6, slots=dk, tips=dt), "hand.L")
    e = np.array([-0.71, 0.0, -0.70])                                         # ทิศพับนิ้ว (เข้าหาตัว)
    for i, (y, L) in enumerate(((-0.062, 0.27), (-0.022, 0.31), (0.020, 0.30), (0.058, 0.25))):
        m.glow(G.crystal(ha + d2 * 0.075 + (0.015, y, 0.0), d2 + e * 0.10 + (0, y * 4.2, 0), L, 0.029, 41 + i, 4, slots=(25, 27, 24, 25), tips=(24, 25, 26, 24), tip=0.55), "claw.L")
    m.glow(G.crystal(ha + d2 * 0.05 + e * 0.02 + (0, -0.05, 0), d2 * 0.75 + e * 0.5 + (0, -0.55, 0), 0.20, 0.028, 46, 4, slots=(25, 27, 24, 25), tips=(24, 25, 26, 24), tip=0.55), "claw.L")
    # ผลึกแทงผ้าขึ้นมาที่บ่าซ้ายและหลัง
    for i, (p, d, L, r, b) in enumerate((((0.185, 0.03, c + 0.17), (0.65, 0.20, 1), 0.31, 0.060, "shoulder.L"), ((0.225, -0.05, c + 0.13), (1, -0.35, 0.75), 0.22, 0.043, "shoulder.L"), ((0.150, 0.13, c + 0.16), (0.35, 0.85, 1), 0.27, 0.050, "chest"),
                                         ((0.105, 0.185, c + 0.06), (0.35, 1, 0.45), 0.21, 0.041, "chest"), ((0.215, 0.11, c + 0.09), (1, 0.7, 0.4), 0.18, 0.036, "shoulder.L"))):
        m.glow(G.crystal(p, d, L, r, 51 + i, 6 if r > 0.055 else 5), b)
    # ---- ไม้เท้าก้านสว่าน: ก้านหกเหลี่ยม เกลียวสว่านช่วงบน หัวเจาะสามง่ามคีบผลึก
    hold = lambda ch: HU.hold(ch, BONES, ".R")
    m.add(hold(S.lathe([(0.0, -STAFF), (0.012, -STAFF + 0.03), (0.024, -STAFF + 0.09), (0.024, -STAFF + 0.17), (0.0165, -STAFF + 0.18), (0.0165, 0.86)], 20, 6, angle=20)), "grip.R")
    for zz in (-0.42, 0.30):
        m.add(hold(S.lathe([(0.026, zz - 0.030), (0.026, zz + 0.030)], 22, 6, angle=20)), "grip.R")
    m.add(hold(S.loft([dict(c=(0, 0, -0.085), r=0.0215), dict(c=(0, 0, 0.085), r=0.0215)], 7, 7)), "grip.R")
    n, V, fc = 20, [], []                                                     # แผ่นเกลียว หน้าตัดเป็นลิ่ม
    for i in range(n + 1):
        t = i / n
        a, zz, ro = t * 2 * math.pi * 2.75, 0.36 + 0.46 * t, 0.036 + 0.052 * t ** 0.8
        ca, sa = math.cos(a), math.sin(a)
        V += [(0.014 * ca, 0.014 * sa, zz + 0.010), (ro * ca, ro * sa, zz + 0.012), (0.014 * ca, 0.014 * sa, zz - 0.012)]
        if i:
            q = 3 * i
            fc += [(q - 3, q - 2, q + 1, q), (q - 2, q - 1, q + 2, q + 1)]
    m.add(hold(S.Chunk(V, fc, 20, None, 60, fslot=[20, 22] * n)), "grip.R")
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.5
        ca, sa = math.cos(a), math.sin(a)
        m.add(hold(S.pipe([(0.012 * ca, 0.012 * sa, 0.82), (0.082 * ca, 0.082 * sa, 0.90), (0.085 * ca, 0.085 * sa, 0.99), (0.045 * ca, 0.045 * sa, 1.09)], (0.020, 0.021, 0.017, 0.003), 20, 4, 5)), "grip.R")
    m.glow(hold(G.crystal((0, 0, 0.90), (0.05, 0.05, 1), 0.36, 0.062, 61, 6, sink=0.18)), "orb")
    m.glow(hold(G.crystal((0.02, 0.01, 0.90), (0.6, 0.2, 1), 0.19, 0.034, 62, 5)), "orb")
    m.glow(hold(G.crystal((-0.02, -0.01, 0.90), (-0.5, -0.5, 1), 0.17, 0.032, 63, 5)), "orb")
    m.add(hold(S.strand([(0.0, 0.02, 0.33), (0.02, 0.05, 0.20), (0.03, 0.055, 0.05), (0.015, 0.06, -0.06)], 0.065, 0.008, 3, side=(1, 0, 0), n=5, taper=(0.7, 1, 0.9, 0))), "grip.R")


class Digger(G.Rig):
    """เสื้อคลุมห้อยตามแรงโน้มถ่วงเองแม้หลังค่อม และชายหน้าหลบเข่าที่ก้าวออกมา  fk 'loose' = (1,) ปิดตัวช่วย (ตอนล้มกองกับพื้น)"""

    def solve(self, c, fk=None):
        out, loc = super().solve(c, fk)
        k = 1 - min(1.0, float((fk or {}).get("loose", (0,))[0]))
        if k > 1e-3:
            D, _ = self.fk_pass(out, loc)
            d = D["hips"] @ np.array([0, 0, -1.0])
            back = math.degrees(math.atan2(d[1], -d[2]))                      # สะโพกก้ม = ผ้าถูกเหวี่ยงไปหลังเท่าไร

            def turn(n, pitch):
                R0 = self.rig.rest[n]
                out[n] = R0.T @ A.ypr(0, pitch, 0) @ R0 @ out[n]

            turn("coat1", -0.72 * back * k)
            for sd in (".L", ".R"):
                v = D["hips"].T @ D["thigh" + sd] @ (self.rig.tail("thigh" + sd) - self.rig.head("thigh" + sd))
                turn("flap" + sd, -max(0.72 * back, 0.92 * math.degrees(math.atan2(-v[1], -v[2])) - 6) * k)
        return out, loc


def animate(H):
    K, sin, cos, pi, s = A.K, math.sin, math.cos, math.pi, H.scale
    grip0 = np.array(BONES["grip.R"][1], float) - np.array(BONES["hand.R"][1], float)
    AH, TL = BONES["foot.L"][1][2], 0.19                                      # สูงของข้อเท้า, ข้อเท้าถึงจุดหมุนปลายเท้า (เมตร)

    def staff(r, f, u=0.0, yaw=35, lean=0, w=1.0):
        """ไม้เท้าโดยบอกตำแหน่งโคน (r, f, u) เมตร พิกัดโลก  lean = หัวไม้เอนออกไปทาง yaw (0 = หน้า + = ซ้าย)"""
        a, y = math.radians(lean), math.radians(yaw)
        g = np.array([r - sin(y) * sin(a) * STAFF, f + cos(y) * sin(a) * STAFF, u + cos(a) * STAFF])
        q = A._rfu(g) - A.ypr(yaw, -90 + lean, 0) @ grip0
        return dict(rhw=(-q[0], -q[1], q[2], w), rhr=(yaw, -90 + lean, 0, w))

    def feet(r=(0.13, -0.10), l=(-0.13, 0.12), rp=20, lp=0, ry=-18, ly=12):
        return {**G.plant("r", r[0], r[1], s, ry, rp, TL, AH), **G.plant("l", l[0], l[1], s, ly, lp, TL, AH)}

    one = (1, 1, 1)
    B = A.merge(A.DEFAULT, G.Rig.EXTRA, hip=(0, -0.05, -0.07), hrot=(6, 20, 0), chest=(4, 34, 0), head=(-8, -46, 0), **staff(0.40, 0.34),
                lh=(-0.34, 0.22, -0.52), re=(0.7, -0.6, -0.5), le=(-0.9, -0.5, 0.0), **feet())
    f0 = {"@claw.L": (0, 0, 8), "*claw.L": one, "*orb": one, "*lens": one, "@coat1": (0, 0, 0), "@coat2": (0, 0, 0), "@flap.L": (0, 0, 0), "@flap.R": (0, 0, 0), "loose": (0, 0, 0)}

    def idle(p):
        a = 2 * pi * p
        tw = max(0, sin(2 * a - 0.5)) ** 6
        return A.merge(B, hip=(0.010 * sin(a), -0.05, -0.072 - 0.014 * (0.5 + 0.5 * sin(a - 0.4))), hrot=(6, 20 + 1.0 * sin(a), 1.5 * sin(a)), chest=(4 - 2 * sin(a), 34 + 3.0 * sin(a), 0),
                       head=(-6 + 12 * sin(a + 0.9), -46 - 3.5 * sin(a) + 3 * sin(2 * a), 5 * sin(a + 0.4)), lh=(-0.34 - 0.012 * sin(a), 0.22 + 0.02 * sin(a + 1), -0.52 + 0.022 * sin(a)),
                       fk={**f0, "@claw.L": (0, 0, 8 - 24 * tw), "*orb": (1.03 + 0.07 * sin(2 * a),) * 3, "*lens": (1.0 + 0.06 * sin(2 * a + 1),) * 3, "@coat1": (2.0 * sin(a), 2.5 * sin(a + 0.6), 1.5 * sin(a)), "@coat2": (2.0 * sin(a - 0.7), 3.5 * sin(a - 0.2), 0)})

    H.func("idle", 2.4, idle)
    # เดิน: ลากขาหลังค่อม ไม้เท้าปักพร้อมเท้าซ้าย
    T, STR, DUTY = 0.92, 0.60, 0.60

    def move(p):
        a, d = 2 * pi * p, {}
        for sd, q, x in (("r", p, 0.115), ("l", p + 0.5, -0.115)):
            f, u, pt = G.foot(q, STR, 0.09, DUTY, 26, TL, AH)
            d[sd + "f"], d[sd + "fr"] = (x, f / s - 0.02, u / s), (-8 if sd == "r" else 8, pt)
        ds = 0.62
        st = A.step((p + 0.5) % 1, STR * ds / DUTY, 0.15, ds)
        tip = 0.42 + st[1]
        lean = math.degrees(math.asin(max(-1, min(1, (-0.03 - 0.62 * st[1]) / STAFF))))
        m = 2 * pi * (p - 0.3)                                                # กึ่งกลางจังหวะที่เท้าขวารับน้ำหนัก
        return A.merge(B, **d, **staff(0.40, tip, st[2], 0, lean), hip=(0.022 * cos(m), -0.02, -0.085 + 0.020 * cos(2 * m)), hrot=(-6 * sin(a + 0.5), 23, 3 * cos(m)), chest=(9 * sin(a + 0.5), 36 + 2.5 * sin(2 * a), -3 * cos(m)),
                       head=(-3 * sin(a + 0.5), -48 - 3 * sin(2 * a + 0.6), -2 * cos(m)), lh=(-0.35 + 0.02 * cos(m), 0.20 + 0.07 * sin(a + 0.9), -0.52 + 0.02 * sin(2 * a)),
                       fk={**f0, "@claw.L": (0, 0, 10 + 7 * sin(2 * a)), "@coat1": (5 * sin(a + 0.2), 7 + 5 * sin(2 * a), 3 * cos(m)), "@coat2": (5 * sin(a - 0.7), 4 + 7 * sin(2 * a - 0.9), 0)})

    H.func("move", T, move)
    # กระสุนผลึก: บิดตัวง้างแขนผลึกไปหลังบ่า -> กระทุ้งไปข้างหน้า กรงเล็บบาน
    H.clip("attack1", [
        K(0, base=B, fk=f0),
        K(0.30, "out", hip=(0.03, -0.13, -0.05), hrot=(20, 8, 2), chest=(34, 10, -6), head=(-44, -16, 2), lhw=(-0.44, -0.16, 1.30, 1), le=(-0.9, -0.3, 0.7), **feet(rp=6, lp=14), fk={"@claw.L": (0, 0, -30), "*claw.L": (1.15,) * 3, "*orb": (1.25,) * 3, "*lens": (1.12,) * 3, "@coat1": (-10, 0, 0), "@coat2": (-6, 0, 0)}),
        K(0.43, "lin", hip=(0.035, -0.16, -0.06), chest=(37, 9, -7), head=(-47, -14, 2), lhw=(-0.45, -0.24, 1.35, 1), fk={"*claw.L": (1.28,) * 3, "*orb": (1.35,) * 3}),
        K(0.53, "in", hip=(-0.03, 0.13, -0.12), hrot=(-16, 24, 0), chest=(-26, 26, 4), head=(34, -44, 0), lhw=(-0.06, 0.92, 1.10, 1), **feet((0.13, -0.16), (-0.13, 0.20), 34, 0), fk={"@claw.L": (0, 0, 46), "*claw.L": (1.05,) * 3, "*orb": one, "@coat1": (14, 12, 0), "@coat2": (10, 14, 0)}),
        K(0.60, "out", hip=(-0.02, 0.09, -0.10), hrot=(-12, 18, 0), chest=(-20, 18, 4), head=(27, -34, 0), lhw=(-0.10, 0.82, 1.24, 1), fk={"@claw.L": (0, 0, 54), "*lens": one, "@coat1": (6, -4, 0), "@coat2": (4, -8, 0)}),
        K(0.78, "io", hrot=(-12, 20, 0), chest=(-19, 23, 4), head=(26, -39, 0), lhw=(-0.10, 0.84, 1.17, 1), fk={"@coat1": (2, 2, 0), "@coat2": (0, 2, 0)}),
        K(1.22, "io", base=B, fk=f0),
    ])
    # ผลึกปะทุจากพื้น: ชูไม้เท้ากับกรงเล็บเหนือหัว -> ทรุดกระแทกโคนไม้และแทงเล็บลงดิน
    slam = feet((0.15, -0.26), (-0.15, 0.24), 46, 0)
    H.clip("attack2", [
        K(0, base=B, fk=f0),
        K(0.34, "out", hip=(0, -0.06, 0.0), hrot=(4, 2, 0), chest=(2, 2, 0), head=(-6, -20, 0), **staff(0.30, 0.20, 0.62, 10, -14), lhw=(-0.44, 0.22, 1.62, 1), le=(-0.9, -0.2, 0.3), **feet((0.13, -0.08), (-0.13, 0.08), 26, 18), fk={"@claw.L": (0, 0, 34), "*claw.L": (1.12,) * 3, "*orb": (1.30,) * 3, "*lens": (1.15,) * 3}),
        K(0.56, "lin", hip=(0, -0.09, 0.012), hrot=(4, -2, 0), chest=(2, -2, 0), head=(-6, -16, 0), **staff(0.30, 0.14, 0.68, 10, -19), lhw=(-0.44, 0.14, 1.68, 1), fk={"*claw.L": (1.25,) * 3, "*orb": (1.50,) * 3, "*lens": (1.3,) * 3}),
        K(0.66, "in", hip=(0, 0.04, -0.33), hrot=(2, 34, 0), chest=(2, 26, 0), head=(-4, -34, 0), **staff(0.32, 0.56, 0.0, 10, 0), lhw=(-0.30, 0.62, 0.40, 1), le=(-0.9, -0.3, 0.5), **slam, fk={"@claw.L": (0, 0, 4), "*claw.L": (1.1,) * 3, "@coat1": (0, 26, 0), "@coat2": (0, 22, 0), "@flap.R": (18, -20, 0), "@flap.L": (0, -4, 0)}),
        K(0.72, "out", hip=(0, 0.05, -0.37), chest=(2, 30, 0), head=(-4, -30, 0), lhw=(-0.30, 0.62, 0.37, 1), fk={"*orb": (1.65,) * 3, "@coat1": (0, 12, 0), "@coat2": (0, 4, 0)}),
        K(1.08, "io", hip=(0, 0.04, -0.34), chest=(2, 27, 0), head=(-4, -40, 0), fk={"*orb": (1.05,) * 3, "*lens": one, "*claw.L": one, "@coat1": (0, 14, 0), "@coat2": (0, 8, 0)}),
        K(1.62, "io", base=B, fk=f0),
    ], over=lambda p, c: A.merge(c, hip=tuple(np.asarray(c["hip"]) + (0, 0, G.shake(p * 1.62, 0.66, 0.028, 0.30)))))
    # ซ่อมพวก: ปักไม้เท้า ยืดหลังตรง ชูแขนผลึก ผลึกเต้นสามจังหวะ -> กวาดปล่อยคลื่นออกไป
    D3 = 1.95

    def pulse(p, c):
        t = p * D3
        k = min(1, max(0, (t - 0.30) / 0.15)) * min(1, max(0, (1.12 - t) / 0.08))
        b = abs(sin(pi * (t - 0.40) / 0.24)) * k
        return A.merge(c, hip=tuple(np.asarray(c["hip"]) + (0, 0, 0.010 * b)), fk={"*orb": (1.0 + 0.55 * b + 0.35 * max(0, 1 - abs(t - 1.20) / 0.16),) * 3, "*claw.L": (1.0 + 0.28 * b,) * 3, "*lens": (1.0 + 0.25 * b,) * 3})

    H.clip("attack3", [
        K(0, base=B, fk=f0),
        K(0.40, "out", hip=(0.01, -0.02, -0.035), hrot=(4, 6, 0), chest=(8, 8, 0), head=(-6, -34, 6), **staff(0.36, 0.38, 0.0, 10, -4), lhw=(-0.36, 0.26, 1.70, 1), le=(-0.9, 0.2, 0.2), fk={"@claw.L": (0, 0, 40)}),
        K(1.02, "lin", hip=(0.01, -0.03, -0.02), hrot=(4, 2, 0), chest=(10, 4, 0), head=(-8, -38, 8), lhw=(-0.34, 0.24, 1.77, 1), fk={"@claw.L": (0, 0, 52)}),
        K(1.14, "in", hip=(-0.02, 0.06, -0.13), hrot=(-4, 20, 0), chest=(-10, 22, 0), head=(10, -40, 0), **staff(0.36, 0.44, 0.0, 10, 10), lhw=(-0.66, 0.54, 1.02, 1), le=(-0.9, -0.3, 0.3), fk={"@claw.L": (0, 0, 58), "@coat1": (0, 16, 0), "@coat2": (0, 14, 0)}),
        K(1.26, "out", hip=(-0.02, 0.05, -0.10), chest=(-13, 19, 0), lhw=(-0.72, 0.42, 1.08, 1), fk={"@coat1": (0, -4, 0), "@coat2": (0, -8, 0)}),
        K(1.45, "io", lhw=(-0.70, 0.42, 1.04, 1), fk={"@coat1": (0, 2, 0), "@coat2": (0, 0, 0)}),
        K(D3, "io", base=B, fk=f0),
    ], over=pulse)
    H.clip("hit", [K(0, base=B, fk=f0), K(0.07, "out", hip=(-0.02, -0.13, -0.04), hrot=(-6, 4, 8), chest=(-16, 6, 8), head=(16, -14, -14), lh=(-0.52, 0.10, -0.36), **feet(rp=4, lp=16), fk={"@claw.L": (0, 0, 50), "*lens": (0.55,) * 3, "*orb": (0.8,) * 3, "@coat1": (0, -14, 0), "@coat2": (0, -10, 0)}),
                   K(0.36, "io", base=B, fk=f0)])
    # ตาย: ผงะ เลนส์วาบ -> เข่าทรุด -> คว่ำหน้า ไม้เท้าหลุดล้มข้างตัว ไฟดับ
    kneel = {**G.plant("r", 0.12, -0.34, s, -8, 62, TL, AH), **G.plant("l", -0.12, -0.30, s, 8, 62, TL, AH)}
    prone = dict(rf=(0.15, -0.785, 0.165 / s), rfr=(-14, 142), lf=(-0.14, -0.770, 0.165 / s), lfr=(20, 138))      # คว่ำ หลังเท้าแนบพื้น
    H.clip("death", [
        K(0, base=B, fk=f0),
        K(0.15, "out", hip=(0, -0.10, -0.03), hrot=(0, 0, 4), chest=(8, 0, 6), head=(0, -14, 10), lhw=(-0.56, 0.10, 1.28, 1), fk={"@claw.L": (0, 0, 60), "*lens": (1.5,) * 3, "*orb": (1.4,) * 3}),
        K(0.46, "in", hip=(0, 0.02, -0.43), hrot=(0, 8, 2), chest=(4, 34, 4), head=(6, 12, 8), lhw=(-0.46, 0.34, 0.46, 1), **staff(0.36, 0.32, 0.0, -30, 16), **kneel, fk={"@claw.L": (0, 0, 10), "*lens": (0.7,) * 3, "*orb": (0.9,) * 3, "loose": (1, 0, 0), "@coat1": (0, 30, 0), "@coat2": (0, 40, 0), "@flap.L": (0, 40, 0), "@flap.R": (0, 42, 0)}),
        K(0.60, "io", hip=(0, 0.04, -0.42), chest=(4, 40, 4), head=(10, 18, 10), **staff(0.38, 0.30, 0.0, -36, 34), fk={"*lens": (0.9,) * 3, "@flap.L": (0, 40, 0), "@flap.R": (0, 42, 0)}),
        K(0.74, "in", hip=(0, 0.03, -0.52), hrot=(3, 44, 0), chest=(4, 20, 4), head=(24, 0, 6), rf=(0.14, -0.70, 0.205 / s), rfr=(-10, 100), lf=(-0.13, -0.68, 0.205 / s), lfr=(14, 98), fk={"@coat1": (0, 4, 0), "@coat2": (0, 10, 0), "@flap.L": (0, 30, 0), "@flap.R": (0, 30, 0)}),
        K(0.84, "in", hip=(0, -0.02, -0.66), hrot=(6, 78, 0), chest=(4, -6, 4), head=(38, -10, 0), lhw=(-0.50, 0.64, 0.215, 1), le=(-0.9, 0.2, 0.3), **staff(0.56, -0.22, 0.02, -12, 86.5), re=(0.9, 0.2, 0.3), **prone, fk={"@claw.L": (0, 0, 40), "*lens": (0.4,) * 3, "*orb": (0.6,) * 3, "@coat1": (0, -14, 0), "@coat2": (0, -8, 0), "@flap.L": (0, 16, 0), "@flap.R": (0, 16, 0)}),
        K(0.91, "out", hip=(0, -0.02, -0.635), chest=(4, -9, 4)),
        K(1.00, "in", hip=(0, -0.02, -0.665), chest=(4, -5, 4), fk={"*lens": (0.05,) * 3, "*orb": (0.4,) * 3}),
        K(1.10, "lin", fk={"*lens": (0.02,) * 3, "*orb": (0.35,) * 3}),
    ])
    # เกิด: ก้านสว่านเจาะพื้นโผล่ขึ้นมาก่อน -> ร่างหมอบถูกดึงตามขึ้นมา -> ยันไม้เท้าลุก เลนส์ติด
    H.clip("spawn", [
        K(0, base=B, hip=(0, 0.0, -0.36), hrot=(4, 34, 0), chest=(2, 48, 0), head=(0, 10, 0), **staff(0.34, 0.40), lhw=(-0.34, 0.46, 0.40, 1), **feet((0.14, -0.20), (-0.14, 0.18), 44, 0), fk={**f0, "!root": (0, 0, -2.25), "*lens": (0.05,) * 3, "*orb": (0.6,) * 3, "@claw.L": (0, 0, -10)}),
        K(0.20, "out", fk={"!root": (0, 0, -1.30), "*orb": (1.4,) * 3}),
        K(0.30, "lin", fk={"!root": (0, 0, -1.24)}),
        K(0.48, "in", fk={"!root": (0, 0, 0.05), "@coat1": (0, -8, 0), "@coat2": (0, -10, 0)}),
        K(0.56, "in", hip=(0, 0.0, -0.40), chest=(2, 54, 0), fk={"!root": (0, 0, 0), "*orb": one, "@coat1": (0, 20, 0), "@coat2": (0, 26, 0)}),
        K(0.80, "io", hip=(0, -0.05, -0.05), hrot=(6, 16, 0), chest=(4, 28, 0), head=(-8, -52, 0), lh=(-0.36, 0.24, -0.50), lhw=(-0.34, 0.46, 0.60, 0), **feet(), fk={"*lens": (1.45,) * 3, "@claw.L": (0, 0, 30), "@coat1": (0, 6, 0), "@coat2": (0, 8, 0)}),
        K(1.00, "io", base=B, fk=f0),
    ])
    return STR / (DUTY * T)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = G.Model(NAME, PAL, ao=0.55, ao_scale=0.9)
    geometry(m)
    m.ground_shade(0.0, 0.9, 0.72)
    ob = m.build(rig)
    H = Digger(rig)
    speed = animate(H)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=1.65, radius=0.45, eye=1.30, walkSpeed=round(speed, 2), attacks=dict(
        attack1=dict(dur=1.22, hit=[0.53], shape="projectile", speed=14, count=1, spread=0, range=14), attack2=dict(dur=1.62, hit=[0.66], shape="aoe", range=9, count=4, delay=0.55),
        attack3=dict(dur=1.95, hit=[1.14], shape="buff", range=9))))
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


if __name__ == "__main__":
    build()
