"""ค้างคาวโคมราง (แรงค์ D) - ค้างคาวในอุโมงค์ที่ทำรังรอบตะเกียงคนเดินราง จนซี่โครงงอกมาเป็นกรงครอบแสงไว้เอง
ซี่โครงเป็นบานพับเหมือนบานเกล็ด อ้าออกตอนกรีดเสียงให้แสงระเบิดออกมา  หางเป็นโซ่ห้อยห่วงพ่วง"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commuter import A, A_unit, Flyer, M, S, Sway, TAU, breakdown, cloth, ribbon, smooth, spike, tint  # noqa: E402

NAME = "lampbat"
PAL = {0: "#443f4a", 1: "#302c38", 2: "#61452a", 3: "#948a74", 4: "#cfc6b2", 5: "#4d3238", 6: "#514759", 7: "#17151c", 20: "#868b99", 21: "#40434f", 22: "#94703a", 24: "#ffb63c", 25: "#fff0bc"}

BONES = {
    "root": (None, (0, 0, 0), (0, 0.12, 0)),
    "hips": ("root", (0, 0.185, 1.37), (0, 0.135, 1.54)),
    "spine": ("hips", (0, 0.135, 1.54), (0, 0.060, 1.70)),
    "chest": ("spine", (0, 0.060, 1.70), (0, -0.030, 1.82)),
    "neck": ("chest", (0, -0.030, 1.82), (0, -0.115, 1.885)),
    "head": ("neck", (0, -0.115, 1.885), (0, -0.36, 1.865)),
    "jaw": ("head", (0, -0.165, 1.850), (0, -0.325, 1.800)),
    "lamp": ("chest", (0, -0.005, 1.735), (0, -0.005, 1.37)),
    "chain1": ("hips", (0, 0.205, 1.35), (0, 0.255, 1.18)),
    "chain2": ("chain1", (0, 0.255, 1.18), (0, 0.270, 1.00)),
    "chain3": ("chain2", (0, 0.270, 1.00), (0, 0.255, 0.80)),
}
for _s, _x in ((".L", 1), (".R", -1)):
    P_ = lambda x, y, z, k=_x: (x * k, y, z)
    BONES["ear1" + _s] = ("head", P_(0.046, -0.130, 1.930), P_(0.140, -0.045, 2.07))
    BONES["ear2" + _s] = ("ear1" + _s, P_(0.140, -0.045, 2.07), P_(0.225, 0.165, 2.300))
    BONES["wing1" + _s] = ("chest", P_(0.085, 0.030, 1.80), P_(0.34, 0.150, 1.93))
    BONES["wing2" + _s] = ("wing1" + _s, P_(0.34, 0.150, 1.93), P_(0.69, -0.030, 2.07))
    BONES["wf1" + _s] = ("wing2" + _s, P_(0.69, -0.030, 2.07), P_(1.04, 0.110, 1.90))
    BONES["wf2" + _s] = ("wing2" + _s, P_(0.69, -0.030, 2.07), P_(0.86, 0.250, 1.60))
    BONES["wf3" + _s] = ("wing2" + _s, P_(0.69, -0.030, 2.07), P_(0.53, 0.300, 1.46))
    BONES["rib" + _s] = ("spine", P_(0.012, 0.130, 1.66), P_(0.012, 0.175, 1.46))
    BONES["leg1" + _s] = ("hips", P_(0.050, 0.175, 1.36), P_(0.085, 0.120, 1.235))
    BONES["leg2" + _s] = ("leg1" + _s, P_(0.085, 0.120, 1.235), P_(0.080, 0.185, 1.09))
HD = {n: np.array(b[1], float) for n, b in BONES.items()}
TL = {n: np.array(b[2], float) for n, b in BONES.items()}


def wing_mesh(m):
    """ปีกซ้าย: พังผืดสี่ผืน (หน้าแขน / ลำตัว-นิ้วใน / นิ้วใน-นิ้วกลาง / นิ้วกลาง-นิ้วปลาย) ขอบหลังเว้าขาดเป็นริ้ว"""
    lp = lambda a, b, t: a + (b - a) * t
    sh, el, wr = HD["wing1.L"], HD["wing2.L"], HD["wf1.L"]
    f1, f2, f3 = TL["wf1.L"], TL["wf2.L"], TL["wf3.L"]
    hip = np.array([0.050, 0.195, 1.40])
    bow = lambda a, b, t, k: lp(a, b, t) + np.array([0, k, k * 0.45]) * math.sin(math.pi * t)

    def fan(a, b, ba, bb, nu, nv, deep, jag, drop=(), bil=0.05):
        def P(u, v):
            cut = 1 - deep * math.sin(math.pi * u) ** 0.8 - jag(u) * (1 if 0.01 < u < 0.99 else 0)
            t = v * cut
            p = lp(bow(wr, a, t, 0.030), bow(wr, b, t, 0.030), u)
            return p + np.array([0.0, 1.0, 0.25]) * bil * math.sin(math.pi * u) * math.sin(math.pi * min(1, v * 0.8 + 0.1))
        return cloth(P, nu, nv, 0.008, 6, 2, W=lambda u, v: {ba: 1 - u, bb: u} if 0 < u < 1 else {ba if u <= 0 else bb: 1.0}, angle=38, drop=drop)

    def body(u, v):
        arm = bow(sh, el, u / 0.45, 0.0) if u < 0.45 else lp(el, wr, (u - 0.45) / 0.55)
        fin = bow(wr, f3, v, 0.030)
        side = lp(sh + (0, 0.01, -0.02), hip, v)
        cut = 0.30 * math.sin(math.pi * u) ** 0.9 + 0.10 * abs(math.sin(u * 14.0)) * (0.05 < u < 0.95)
        low = lp(hip, f3, u)
        low = lp(low, arm, cut)
        top = arm
        c = lp(top, low, v) + lp(side, fin, u) - lp(lp(sh, wr, u), lp(hip, f3, u), v)
        return c + np.array([0, 1.0, 0.2]) * 0.055 * math.sin(math.pi * u) * math.sin(math.pi * min(1, v))

    def bw(u, v):
        a = {"wing1.L": 1 - smooth(0.36, 0.54, u), "wing2.L": smooth(0.36, 0.54, u)}
        o = {k: x * (1 - v) * (1 - u ** 6) for k, x in a.items()}
        e = (1 - u) ** 2.2
        o["chest"] = o.get("chest", 0) + e * (1 - v) * 0.6
        o["hips"] = e * v
        o["wf3.L"] = u ** 1.3 * (v + (1 - v) * u ** 6)
        o["wing1.L"] = o.get("wing1.L", 0) + v * (1 - e) * (1 - u ** 1.3) * 0.6
        o["wing2.L"] = o.get("wing2.L", 0) + v * (1 - e) * (1 - u ** 1.3) * 0.4
        q = sorted(o.items(), key=lambda k: -k[1])[:4]
        return {k: x for k, x in q if x > 0.01}

    parts = [cloth(body, 7, 3, 0.008, 6, 2, W=bw, angle=38, drop={(3, 1)}),
             fan(f3, f2, "wf3.L", "wf2.L", 4, 3, 0.26, lambda u: 0.12 * (0.4 < u < 0.6), {(2, 2)}),
             fan(f2, f1, "wf2.L", "wf1.L", 4, 3, 0.30, lambda u: 0.10 * (u < 0.3))]
    pro = [sh + (0.01, -0.03, 0.01), el, wr]
    parts.append(cloth(lambda u, v: lp(lp(pro[0], pro[2], u) + np.array([0, 0.02, -0.03]) * math.sin(math.pi * u), body(u, 0.0), v), 4, 1, 0.006, 6, 2,
                       W=lambda u, v: {"wing1.L": 1 - smooth(0.3, 0.7, u), "wing2.L": smooth(0.3, 0.7, u)} if 0.05 < u < 0.95 else {"wing1.L" if u < 0.5 else "wing2.L": 1.0}, angle=38, flip=True))
    for c in parts:
        m.add(tint(c, lambda p: 0.84 + 0.20 * smooth(1.45, 1.95, p[2])), mir=True)
    # กระดูกนิ้ว + ตะขอหัวแม่มือ
    for a, b, r0, bn in ((wr, f1, 0.0125, "wf1.L"), (wr, f2, 0.0105, "wf2.L"), (wr, f3, 0.0105, "wf3.L")):
        m.add(S.pipe([bow(a, b, t, 0.034) + (0, 0.004, 0.002) for t in (0, 0.33, 0.66, 1.0)], (r0, r0 * 0.75, r0 * 0.25), 0, 4, 4), bone=bn, mir=True)
    m.add(S.pipe([wr + (0, 0.01, 0), wr + (0.015, -0.055, 0.055), wr + (0.055, -0.095, 0.045), wr + (0.085, -0.105, 0.0)], (0.017, 0.014, 0.008, 0.001), 3, 4, 5, cap=False), bone="wing2.L", mir=True)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.6)
    h = HD
    # ---- ลำตัว: สันหลังโค้ง สะบัก เชิงกราน แขนปีก (ผอมจนเห็นโครง)
    b = S.Sculpt(0, voxel=0.0125, adapt=0.35, wsoft=0.022)
    b.tube([(0, 0.190, 1.36), (0, 0.165, 1.50), (0, 0.105, 1.66), (0, 0.030, 1.79), (0, -0.045, 1.845)], [0.044, 0.034, 0.042, 0.058, 0.050], ["hips", "spine", "chest", "neck"], k=0.03, n=9)
    b.add(S.ell((0, 0.018, 1.795), (0.098, 0.066, 0.060), (30, 0, 0)), 0.04, "chest")
    b.add(S.ell((0.078, 0.034, 1.800), (0.050, 0.044, 0.052)), 0.03, "wing1.L", mir=True)
    b.add(S.ell((0, 0.185, 1.375), (0.060, 0.046, 0.050)), 0.03, "hips")
    b.tube([h["wing1.L"], (h["wing1.L"] + h["wing2.L"]) / 2 + (0, 0.012, 0.012), h["wing2.L"]], [0.036, 0.026, 0.019], "wing1.L", k=0.014, n=4, mir=True)
    b.tube([h["wing2.L"], (h["wing2.L"] + h["wf1.L"]) / 2 + (0, 0.0, 0.012), h["wf1.L"]], [0.020, 0.0175, 0.017], "wing2.L", k=0.010, n=4, mir=True)
    b.tube([h["leg1.L"], h["leg2.L"]], [0.026, 0.014], "leg1.L", k=0.02, n=3, mir=True)
    b.tube([h["leg2.L"], TL["leg2.L"]], [0.013, 0.010], "leg2.L", k=0.01, n=3, mir=True)
    m.sculpt(b, tris=520)
    for i in range(4):                                                     # กรงเล็บเท้า
        a = (i - 1.5) * 0.55
        m.add(spike(TL["leg2.L"] + (0, 0, 0.006), (0.050 * math.sin(a), -0.050 * math.cos(a), -0.062), 0.0095, 3), bone="leg2.L", mir=True)
    for i in range(7):                                                     # หนามสันหลัง (เห็นจากด้านบน-หลัง)
        t = i / 6
        p = S.catmull([(0, 0.232, 1.38), (0, 0.205, 1.51), (0, 0.150, 1.66), (0, 0.070, 1.82)], 7)[i]
        l = 0.070 + 0.055 * math.sin(math.pi * (0.25 + 0.6 * t))
        m.add(spike(p + (0, -0.022, -0.006), A_unit(np.array((0, 0.80, 0.30 + 0.5 * t))) * l, 0.021, 3), bone="hips" if i < 2 else "spine" if i < 5 else "chest")
    # ---- ขนแผงคอ
    for i in range(9):
        a = math.radians(-20 + i * 27.5)
        c, s = math.cos(a), math.sin(a)
        l = 0.115 + 0.045 * (i % 2)
        p0 = np.array([0.048 * c, -0.040 + 0.030 * s, 1.835 + 0.036 * s])
        m.add(ribbon([p0, p0 + (0.050 * c, 0.052, 0.022 + 0.030 * s), p0 + (0.075 * c, 0.052 + l * 0.8, 0.010 + 0.036 * s)], 0.060, 0.022, 1, (-s, 0.1, c), 3, (0.9, 1, 0)), bone={"chest": 0.6, "neck": 0.4})
    # ---- ซี่โครงบานเกล็ดครอบโคม
    for i in range(5):
        t = i / 4
        z = 1.715 - 0.300 * t
        y = 0.118 + 0.078 * t
        w = 0.142 + 0.030 * math.sin(math.pi * (0.15 + 0.75 * t))
        dz = -0.034 - 0.022 * t
        pts = [(0.014, y, z), (w * 0.74, y + 0.004, z + 0.024), (w, 0.010 + 0.03 * t, z + dz * 0.2), (w * 0.80, -0.108 + 0.02 * t, z + dz), (0.034 + 0.014 * (i % 2), -0.158 + 0.030 * t, z + dz * 1.5)]
        m.add(S.pipe(pts, (0.0160, 0.0165, 0.0145, 0.0115, 0.002), 3, 4, 7, cap=False), bone="rib.L", mir=True)
    # ---- ตะเกียงราง: ฝาครอบระบายลม แก้วเรืองแสง ฐานถัง ลวดกันกระแทก
    lz = 1.545
    sl = lambda prof, sg=9, **k: m.add(S.lathe(prof, 21, sg, (0, -0.005, lz), **k), bone="lamp")
    sl([(0.050, -0.175), (0.092, -0.160), (0.094, -0.108), (0.074, -0.094)], fslots=[21, 21, 22])
    sl([(0.072, -0.098), (0.090, -0.045), (0.093, 0.0), (0.086, 0.050), (0.068, 0.090)], fslots=[24] * 4)
    sl([(0.070, 0.086), (0.108, 0.088), (0.104, 0.106), (0.062, 0.140), (0.056, 0.162), (0.066, 0.166), (0.0, 0.200)], fslots=[22, 22, 21, 24, 21, 21])
    for a in (-90, 30, 150):                                                # เปลวไฟในแก้ว เห็นได้รอบด้าน
        q = [(-0.022, -0.060), (0.022, -0.060), (0.034, -0.026), (0.018, 0.010), (0.006, 0.060), (-0.010, 0.022), (-0.032, -0.020)]
        t = math.radians(a)
        m.add(S.Chunk([(0.0965 * math.cos(t) - x * math.sin(t), 0.0965 * math.sin(t) + x * math.cos(t) - 0.005, lz + z) for x, z in q], [tuple(range(7))], 25), bone="lamp")
    for i in range(4):
        a = i * TAU / 4 + 0.785
        c, s = math.cos(a), math.sin(a)
        m.add(S.pipe([(0.090 * c, 0.090 * s - 0.005, lz - 0.106), (0.104 * c, 0.104 * s - 0.005, lz), (0.096 * c, 0.096 * s - 0.005, lz + 0.092)], 0.0065, 20, 3, 3, cap=False), bone="lamp")
    # ---- หางโซ่ + ห่วงพ่วง
    ch = [HD["chain1"], HD["chain2"], HD["chain3"], TL["chain3"]]
    n = 7
    for i in range(n):
        t = (i + 0.5) / n * 3
        k = min(int(t), 2)
        p = ch[k] + (ch[k + 1] - ch[k]) * (t - k)
        d = A_unit(ch[k + 1] - ch[k])
        sd = np.array([1.0, 0, 0]) if i % 2 else A_unit(np.cross(d, (1.0, 0, 0)))
        pts = [p + sd * 0.020 * math.cos(a) + d * 0.043 * math.sin(a) for a in np.linspace(0, TAU, 7)]
        m.add(S.pipe(pts, 0.0080, 20 if i % 2 else 21, 3, 7, cap=False), bone=f"chain{k + 1}")
    e = TL["chain3"]
    m.add(S.pipe([e + (0, 0, 0.03), e + (0, 0.004, -0.02), e + (0, 0.054, -0.075), e + (0, 0.020, -0.135), e + (0, -0.050, -0.112), e + (0, -0.064, -0.050)], (0.014, 0.021, 0.019, 0.011, 0.002), 21, 5, 7), bone="chain3")
    # ---- หัว: หน้าสั้นยับ จมูกใบ ปากกว้างฟันเข็ม
    k = S.Sculpt(0, voxel=0.0098, adapt=0.3)
    k.add(S.ell((0, -0.165, 1.905), (0.070, 0.082, 0.062)), 0.02, "head")
    k.add(S.ell((0, -0.250, 1.884), (0.046, 0.066, 0.038), (6, 0, 0)), 0.03, "head")
    k.add(S.ell((0.036, -0.215, 1.932), (0.028, 0.046, 0.017), (16, 0, 24)), 0.014, "head", mir=True)
    k.add(S.ell((0.040, -0.205, 1.868), (0.026, 0.048, 0.028)), 0.02, "head", mir=True)
    k.cut(S.ell((0.043, -0.250, 1.913), (0.021, 0.028, 0.013), (18, 0, 30)), 0.006, mir=True)
    k.cut(S.box((0, -0.27, 1.838), (0.09, 0.12, 0.020), 0, (8, 0, 0)), 0.01)
    m.sculpt(k, tris=300, field=False)
    m.add(S.slab([(-0.020, 0.0), (0.020, 0.0), (0.026, 0.024), (0.010, 0.040), (0.0, 0.082), (-0.010, 0.040), (-0.026, 0.024)], 0.012, 5, "xz", 0.004).xform(S.rot_xyz((-26, 0, 0)), (0, -0.306, 1.893)), bone="head")
    j = S.Sculpt(1, voxel=0.0095, adapt=0.35)
    j.add(S.cone((0, -0.175, 1.846), (0, -0.300, 1.815), 0.040, 0.024), 0.02, "jaw")
    j.add(S.ell((0.030, -0.185, 1.852), (0.022, 0.044, 0.022)), 0.02, "jaw", mir=True)
    j.cut(S.ell((0, -0.250, 1.852), (0.030, 0.082, 0.020), (14, 0, 0)), 0.008)
    m.sculpt(j, tris=100, field=False)
    m.add(S.bbox((0, -0.235, 1.836), (0.024, 0.062, 0.006), 24, 0, (14, 0, 0)), bone="jaw")            # คอหอยเรืองแสง เห็นเฉพาะตอนอ้าปาก
    for y, l, x in ((-0.306, 0.040, 0.016), (-0.292, 0.024, 0.028), (-0.262, 0.030, 0.036), (-0.232, 0.022, 0.040)):
        m.add(spike((x, y, 1.862), (0, -0.004, -l), 0.0080, 4), bone="head", mir=True)
        m.add(spike((x * 0.86, y + 0.012, 1.822 + (y + 0.306) * 0.25), (0, 0, l * 0.85), 0.0070, 4), bone="jaw", mir=True)
    m.add(S.slab([(-0.026, -0.005), (-0.004, 0.010), (0.026, 0.008), (0.006, -0.010)], 0.012, 24, "yz").xform(S.rot_xyz((20, 0, -32)), (0.046, -0.252, 1.914)), bone="head", mir=True)
    # ---- หูยาวโค้งเหมือนใบเคียว กางออกข้างแล้วตวัดไปหลัง (ข้างขวาแหว่ง)
    for sx in (1, -1):
        sd = ".L" if sx > 0 else ".R"

        def ear(u, v, sx=sx):
            c = S.catmull([(0.046, -0.130, 1.930), (0.098, -0.100, 2.010), (0.150, -0.030, 2.090), (0.205, 0.075, 2.175), (0.225, 0.165, 2.300)], 17)
            q = v * 16
            i = min(int(q), 15)
            p = c[i] + (c[i + 1] - c[i]) * (q - i)
            w = 0.046 * (0.55 + 0.45 * smooth(0, 0.18, v)) * (1 - v ** 2.4) * (1 + 0.22 * math.sin(v * 21) * (u > 0.7))
            if sx < 0 and 0.40 < v < 0.72 and u > 0.6:
                w *= 0.30
            a = (u - 0.5) * 2
            up = np.array([-0.62, -0.10, 0.62]) * (1 - v * 0.4)
            p = p + up * a * w + np.array([0.3, 0.75, 0.2]) * (0.030 * (1 - a * a) * (1 - v))
            return p[0] * sx, p[1], p[2]

        m.add(cloth(ear, 4, 5, 0.010, 5, 0, W=lambda u, v, sd=sd: {"ear1" + sd: 1 - smooth(0.42, 0.68, v), "ear2" + sd: smooth(0.42, 0.68, v)} if 0.42 < v < 0.68 else {("ear1" if v < 0.5 else "ear2") + sd: 1.0}, flip=sx > 0))
    wing_mesh(m)
    ob = m.build(rig)
    if os.environ.get("TRIS"):
        breakdown(m)
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, META)
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


META = dict(height=2.2, radius=0.42, eye=1.88, walkSpeed=3.4, hover=1.6, attacks=dict(
    attack1=dict(dur=1.2, hit=[0.60], shape="leap", range=4.5, radius=1.1), attack2=dict(dur=1.55, hit=[0.68, 0.86], shape="arc", range=4.2, arc=70)))


def wings(lift=0.0, sweep=0.0, el=0.0, elr=0.0, fold=0.0, tip=0.0, tw=0.0):
    """ท่าปีก (องศา): lift ยก  sweep ลู่หลัง  el ศอกพับหลัง  elr ศอกยก  fold หุบนิ้ว  tip ปลายงอนขึ้น  tw บิดใบปีก"""
    o = {}
    for s, x in ((".L", 1), (".R", -1)):
        o["@wing1" + s] = (x * sweep, tw, x * lift)
        o["@wing2" + s] = (x * el, 0, x * elr)
        o["@wf1" + s] = (x * fold, 0, x * tip)
        o["@wf2" + s] = (x * fold * 0.55, 0, x * tip * 0.9)
        o["@wf3" + s] = (x * fold * 0.12, 0, x * tip * 0.7)
    return o


def beat(p, amp=38.0, up=6.0, deep=1.0, sweep=0.0):
    """กระพือหนึ่งจังหวะ p 0..1: ฟาดลงกางเต็ม -> พับศอกหุบนิ้วดึงขึ้น"""
    a = TAU * p
    c, s = math.cos(a), math.sin(a)
    rise = max(0.0, -s)
    return wings(lift=up + amp * c, sweep=sweep - 10 * s * deep, el=26 * rise * deep, elr=14 * math.cos(a - 0.9) * deep - 6 * rise, fold=24 * rise * deep, tip=-26 * math.sin(a + 0.25) * deep, tw=-7 * s * deep)


def mixw(a, b, w):
    return {k: tuple(np.asarray(a[k]) * (1 - w) + np.asarray(b[k]) * w) for k in a}


def animate(rig):
    ribax = A_unit(TL["rib.L"] - HD["rib.L"])
    r = Flyer(rig, ["hips", "spine", "chest"], neck=["neck", "head"], jaw="jaw")
    r.setup([Sway([["chain1", "chain2", "chain3"]], freq=(3.0, 1.0), drag=1.6),
             Sway([["ear1.L", "ear2.L"], ["ear1.R", "ear2.R"]], freq=(26, 15), drag=5.0, grav=0.0, limit=60),
             Sway([["lamp"]], freq=12.0, drag=2.0, limit=13),
             Sway([["leg1.L", "leg2.L"], ["leg1.R", "leg2.R"]], freq=(11, 7), drag=2.5, floor=0.03)],
            dict(ribs=[("rib.L", -ribax, 62.0), ("rib.R", ribax, 62.0)]))
    K = A.K
    hov = dict(body=(0, 0, 0.0), brot=(0, -4, 0), chest=(0, 4, 0), neck=(0, 6, 0), head=(0, 4, 0), jaw=(6,))

    def idle(p):
        q = p * 4 % 1.0
        s, c = math.sin(TAU * p), math.cos(TAU * p)
        lift = 0.045 * math.sin(TAU * (q - 0.02)) * -1
        return dict(hov, root=(0.05 * s, 0.03 * math.sin(2 * TAU * p), lift + 0.05 * c), brot=(4 * c, -4 + 3 * math.cos(TAU * q), 5 * s), neck=(9 * math.sin(TAU * p + 0.6), 6 - 3 * math.cos(TAU * q), 0), head=(16 * math.sin(TAU * p + 0.4), 4, 10 * s),
                    jaw=(5 + 5 * max(0, s),), ribs=(0.05 + 0.05 * s,), fk=beat(q, 36, 8))

    r.func("idle", 2.0, idle)

    def move(p):
        q = p * 2 % 1.0
        s = math.sin(TAU * p)
        return dict(hov, root=(0.04 * s, 0, -0.06 * math.sin(TAU * q)), brot=(0, 30 + 5 * math.cos(TAU * q), 7 * s), chest=(0, -4, 0), neck=(-4 * s, -14 - 4 * math.cos(TAU * q), 0), head=(0, -12, -6 * s), jaw=(12,), ribs=(0.06,),
                    fk=beat(q, 46, 4, 1.15, sweep=8))

    r.func("move", 0.8, move, wind=(0, -META["walkSpeed"], 0))

    # โฉบกัด: ลอยถอยขึ้น ปีกชูสูง -> ทิ้งตัวดิ่ง ปีกลู่ -> งับแล้วกางปีกเบรก
    hi = wings(58, -14, -8, 16, -4, 12, -10)
    dive = wings(24, 62, 26, 4, 46, 6, 10)
    brake = wings(18, -34, -10, 10, -6, 22, -22)
    r.clip("attack1", [K(0, base=hov, fk=beat(0.0, 36, 8)), K(0.12, "io", root=(0, -0.05, -0.10), brot=(0, 6, 0), fk=wings(-30, 4, 4, 0, 6, 8)), K(0.32, "out", root=(0, -0.24, 0.32), brot=(0, -26, 0), chest=(0, -10, 0), neck=(0, 22, 0), head=(0, 10, 0), jaw=(26,), ribs=(0.10,), fk=hi),
                       K(0.45, "io", root=(0, -0.30, 0.36), brot=(0, -31, 0), jaw=(40,), ribs=(0.16,), fk=wings(64, -18, -10, 18, -4, 14, -12)),
                       K(0.55, "in", root=(0, 0.32, -0.26), brot=(0, 44, 0), chest=(0, 4, 0), neck=(0, -34, 0), head=(0, -18, 0), jaw=(58,), ribs=(0.0,), fk=dive),
                       K(0.62, "out", root=(0, 0.58, -0.44), brot=(0, 22, 0), chest=(0, 10, 0), neck=(0, -4, 0), head=(0, 10, 0), jaw=(0,), fk=mixw(dive, brake, 0.35)),
                       K(0.76, "out", root=(0, 0.52, -0.30), brot=(6, -26, 6), neck=(12, 14, 0), head=(18, 8, -14), jaw=(3,), fk=brake),
                       K(0.94, "io", root=(0, 0.22, 0.02), brot=(0, -10, 0), chest=(0, 4, 0), neck=(-6, 8, 0), head=(-8, 4, 6), fk=wings(-34, 6, 6, -4, 6, 8)), K(1.2, "io", base=hov, root=(0, 0, 0), ribs=(0.05,), fk=beat(0.0, 36, 8))])

    # กรีดเสียง: ห่อปีกปิดแสง -> กระชากอ้าทั้งปีก ซี่โครง ปาก ตัวสั่นตามคลื่นเสียง
    wrap = wings(-8, -78, -46, 4, 30, -10, 6)
    burst = wings(30, 10, -14, 10, -10, 16, -8)
    shake = lambda p, c: {**c, "head": (c["head"][0] + 5 * math.sin(p * 190) * smooth(0.40, 0.44, p) * (1 - smooth(0.62, 0.72, p)), c["head"][1], c["head"][2]),
                          "root": (c["root"][0] + 0.012 * math.sin(p * 230) * smooth(0.40, 0.44, p) * (1 - smooth(0.62, 0.72, p)), c["root"][1], c["root"][2])}
    r.clip("attack2", [K(0, base=hov, fk=beat(0.0, 36, 8)), K(0.26, "out", root=(0, -0.10, 0.10), brot=(0, -14, 0), chest=(0, 16, 0), neck=(0, 30, 0), head=(0, 26, 0), jaw=(0,), ribs=(-0.10,), fk=wrap),
                       K(0.54, "io", root=(0, -0.17, 0.06), brot=(0, -20, 0), chest=(0, 22, 0), neck=(0, 38, 0), head=(0, 30, 0), ribs=(-0.14,), fk=wings(-12, -84, -52, 4, 34, -12, 6)),
                       K(0.64, "in", root=(0, 0.16, 0.10), brot=(0, -12, 0), chest=(0, -14, 0), neck=(0, 20, 0), head=(0, 14, 0), jaw=(64,), ribs=(1.05,), fk=burst),
                       K(0.72, "out", root=(0, 0.22, 0.08), brot=(0, -15, 0), chest=(0, -18, 0), neck=(0, 24, 0), head=(0, 18, 0), jaw=(70,), ribs=(1.18,), fk=wings(40, 4, -16, 12, -12, 20, -10)), K(1.05, "io", root=(0, 0.16, 0.04), jaw=(62,), ribs=(1.0,), fk=wings(26, 8, -8, 6, -6, 8, -6)),
                       K(1.25, "io", root=(0, 0.02, -0.08), brot=(0, 8, 0), chest=(0, 10, 0), neck=(0, 18, 0), head=(0, 14, 0), jaw=(10,), ribs=(0.1,), fk=wings(-32, 6, 8, -4, 8, 6)), K(1.55, "io", base=hov, root=(0, 0, 0), ribs=(0.05,), fk=beat(0.0, 36, 8))], over=shake)

    r.clip("hit", [K(0, base=hov, fk=beat(0.0, 36, 8)), K(0.07, "out", root=(0.05, -0.22, 0.05), brot=(-16, -34, 14), chest=(-10, -10, 0), neck=(-24, -20, 0), head=(-18, -14, 18), jaw=(44,), ribs=(0.25,), fk=wings(12, -46, -24, 8, 14, 20)),
                   K(0.20, "io", root=(0.02, -0.14, -0.12), brot=(4, 6, -8), neck=(8, 16, 0), head=(6, 10, -8), jaw=(10,), ribs=(0.05,), fk=wings(-26, 4, 8, 0, 10, 6)), K(0.37, "io", base=hov, root=(0, 0, 0), fk=beat(0.0, 36, 8))])

    # ตาย: ปีกหมดแรง หมุนคว้างตกพื้น โคมกระแทก ซี่โครงอ้าค้าง ปีกแผ่ราบ
    r.clip("death", [K(0, base=hov, fk=beat(0.0, 36, 8)), K(0.14, "out", root=(0, -0.10, 0.12), brot=(0, -30, 0), neck=(0, -26, 0), head=(0, -20, 0), jaw=(56,), ribs=(0.4,), fk=wings(48, -30, -10, 10, 0, 16)),
                     K(0.50, "in", root=(0.06, -0.06, -1.02), brot=(38, 34, 20), chest=(0, 10, 0), neck=(0, 20, 0), head=(0, 16, 10), jaw=(30,), ribs=(0.2,), fk=wings(66, 20, 20, 10, 26, 10)),
                     K(0.58, "out", root=(0.06, -0.04, -1.13), brot=(44, 58, 8), chest=(4, 0, 0), neck=(10, -22, 0), head=(16, -20, 14), jaw=(24,), ribs=(0.62,), fk=wings(30, 14, 12, 0, 20, 4)),
                     K(0.76, "in", root=(0.06, 0.0, -1.165), brot=(46, 72, 4), chest=(4, -8, 0), neck=(14, -34, 0), head=(20, -22, 14), jaw=(16,), ribs=(0.72,), fk=wings(-5, 10, 8, -6, 16, -4)), K(1.15, "lin", root=(0.06, 0.0, -1.165))])

    # เกิด: ดักแด้ปีกหมุนผุดจากพื้น -> สะบัดกางพรึ่บ
    coc = wings(-34, -86, -58, -6, 44, -14, 8)
    r.clip("spawn", [K(0, root=(0, 0, -2.3), brot=(-210, 14, 0), chest=(0, 26, 0), neck=(0, 44, 0), head=(0, 34, 0), jaw=(0,), ribs=(-0.12,), fk=coc), K(0.46, "out", root=(0, 0, 0.02), brot=(-26, 8, 0), fk=coc),
                     K(0.56, "io", root=(0, 0, 0.0), brot=(0, 12, 0), chest=(0, 28, 0), fk=wings(-38, -90, -60, -6, 46, -14, 8)), K(0.65, "in", root=(0, 0, 0.10), brot=(0, -18, 0), chest=(0, -12, 0), neck=(0, 16, 0), head=(0, 12, 0), jaw=(50,), ribs=(0.8,), fk=wings(40, -6, -12, 14, -10, 20, -8)),
                     K(0.80, "out", root=(0, 0, 0.02), brot=(0, -6, 0), chest=(0, 4, 0), neck=(0, 6, 0), head=(0, 4, 0), jaw=(14,), ribs=(0.1,), fk=wings(-26, 6, 6, -4, 6, 6)), K(1.0, "io", base=hov, root=(0, 0, 0), ribs=(0.05,), fk=beat(0.0, 36, 8))], floor=False)


if __name__ == "__main__":
    build()
