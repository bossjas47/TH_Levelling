"""เมือกท่อ (แรงค์ E) - น้ำมันดำเหนียวที่กลืนตลาดนัดทั้งซอยลงท่อ กองเมือกหย่อนยานเอียงข้าง ปากฉีกเป็นแผลกว้าง ฟันเศษแก้ว
ตาเรืองเล็ก ๆ ผุดกระจายไม่เป็นระเบียบ (มีที่หลังด้วย) ลึกในคอมีตาดวงใหญ่ เบิกขึ้นตอนจะกัด = สัญญาณบอกจังหวะโจมตี
ลากตัวเองด้วยแขนยืดข้างขวาที่ยาวผิดส่วน หลังแบกซากตลาด: เก้าอี้พลาสติกหงาย ไม้เสียบ ขวดแตก ผ้าใบขาด กระป๋อง"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

NAME = "slime"
PAL = {1: "#100e16", 2: "#7a6448", 3: "#a8332c", 4: "#746b56", 5: "#6d2a2a", 6: "#57505f",
       20: "#4d495c", 21: "#c3d2c0", 22: "#557f5c", 23: "#83818a", 24: "#c8ff6a"}
TAR, DARK, GLASS, GREEN, TIN, GLOW = 20, 1, 21, 22, 23, 24

BONES = {
    "root": (None, (0, 0, 0), (0, 0.1, 0)),
    "base": ("root", (0, 0.08, 0.02), (0, 0.08, 0.28)),
    "mid": ("base", (0, 0.08, 0.28), (0, 0.07, 0.50)),
    "top": ("mid", (0, 0.10, 0.46), (0.03, 0.02, 0.88)),
    "lip": ("top", (0, -0.16, 0.66), (0, -0.40, 0.58)),
    "jaw": ("base", (0, 0.06, 0.26), (0, -0.44, 0.24)),
    "eye": ("mid", (0, 0.00, 0.41), (0, -0.12, 0.41)),
    "stool": ("top", (0.12, 0.16, 0.80), (0.20, 0.26, 0.98)),
    "armR1": ("base", (-0.34, 0.02, 0.40), (-0.67, -0.02, 0.47)),
    "armR2": ("armR1", (-0.67, -0.02, 0.47), (-0.74, -0.42, 0.14)),
    "armR3": ("armR2", (-0.74, -0.42, 0.14), (-0.74, -0.60, 0.0)),
    "armL1": ("base", (0.36, -0.02, 0.22), (0.60, -0.10, 0.25)),
    "armL2": ("armL1", (0.60, -0.10, 0.25), (0.66, -0.30, 0.10)),
    "armL3": ("armL2", (0.66, -0.30, 0.10), (0.67, -0.42, 0.0)),
    "tail1": ("base", (0, 0.40, 0.13), (0.03, 0.66, 0.07)),
    "tail2": ("tail1", (0.03, 0.66, 0.07), (-0.05, 0.94, 0.03)),
}


# ---------------------------------------------------------------- ตัวช่วยเฉพาะไฟล์
def snap(sc, p, n=14):
    """ดึงจุดไปแนบผิวก้อนดินน้ำมัน -> (จุด, ทิศตั้งฉาก)"""
    P = S.v3(p).reshape(1, 3)
    for _ in range(n):
        P = P - sc.grad(P) * sc.dist(P)[:, None]
    return P[0], sc.grad(P)[0]


def sculpt_chunk(m, sc, tris, shade=None, field=True):
    """เหมือน m.sculpt แต่ปรับสีจุดตามตำแหน่งได้ shade(V, N) -> (N,) หรือ (N,3)"""
    ch = M._decimate(sc.mesh(), tris, sc)
    if shade is not None:
        c = np.asarray(shade(ch.v, ch.n), np.float32)
        ch.c = ch.c * (c[:, None] if c.ndim == 1 else c)
    seen, keep = set(), []                                                # การลดโพลีกอนอาจทิ้งหน้าซ้ำไว้
    for f in ch.f:
        k = frozenset(int(i) for i in f)
        if len(k) == len(f) and k not in seen:
            seen.add(k)
            keep.append(f)
    ch.f = keep
    m.chunks.append(ch)
    if field:
        m.field.append(sc)
    return ch


def eye_chunk(r, squash=0.6, seg=7, slit=0.16):
    """ตาเรือง 1 ดวง หันไปทาง +Z: ขอบเบ้าดำ เลนส์เรือง รูม่านตาผ่า (~23 สามเหลี่ยม)"""
    V, F, fs = [], [], []
    for rad, z in ((1.75, -0.45), (1.0, 0.16)):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            V.append((math.cos(a) * r * rad, math.sin(a) * r * rad * squash, z * r))
    V.append((0, 0, 0.42 * r))
    for i in range(seg):
        j = (i + 1) % seg
        F.append((i, j, seg + j, seg + i)); fs.append(DARK)
        F.append((seg + i, seg + j, 2 * seg)); fs.append(GLOW)
    if slit:
        k = len(V)
        V += [(-slit * r, 0, 0.50 * r), (0, -0.92 * r * squash, 0.34 * r), (slit * r, 0, 0.50 * r), (0, 0.92 * r * squash, 0.34 * r)]
        F.append((k, k + 1, k + 2, k + 3)); fs.append(DARK)
    return S.Chunk(V, F, GLOW, None, 60, fslot=fs)


def eyeball(m, sc, p, r, bone, roll=0.0, squash=0.6, slit=0.16):
    c, n = snap(sc, p)
    m.add(eye_chunk(r, squash, slit=slit).xform(S.basis_from_dir(n) @ S.rot_xyz((0, 0, roll)), c + n * r * 0.10), bone=bone)


def shard(l, w, slot, seed):
    """เศษแก้วสามเหลี่ยมคม โคนอยู่ที่จุดกำเนิด ปลายชี้ +Z (9 สามเหลี่ยม)"""
    rng = np.random.RandomState(seed)
    a = [math.radians(d + rng.uniform(-18, 18)) for d in (90, 215, 325)]
    b = [(math.cos(t) * w, math.sin(t) * w * 0.5, -0.03) for t in a]
    q = rng.uniform(0.35, 0.65)
    c = [(x * rng.uniform(0.6, 0.95), y * 0.8, l * q) for x, y, _ in b]
    V = b + c + [(rng.uniform(-0.4, 0.4) * w, 0, l)]
    F = [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 6), (4, 5, 6), (5, 3, 6)]
    return S.Chunk(V, F, slot, None, 20)


def lip_point(sc, x, zc, up):
    """ขอบริมฝีปากหน้าสุดที่ตำแหน่ง x (up = ริมฝีปากบน)"""
    s = 1 if up else -1
    zs = zc + s * np.arange(0, 0.26, 0.008)
    for y in np.arange(-0.62, -0.05, 0.008):
        d = sc.dist(np.stack([np.full(len(zs), x), np.full(len(zs), y), zs], 1))
        if d[0] > 0 and (d < -0.012).any():
            return np.array([x, y, zs[int(np.argmax(d < 0))]])
    return None


class Goo(A.Beast):
    """Beast ที่ลำตัวยืดหดได้: ช่องเพิ่ม s_<กระดูก> = (กว้าง, สูงตามแนวกระดูก, ลึก)  t_<กระดูก> = เลื่อน (ขวา, หน้า, บน)"""

    def __init__(self, rig, sq=(), mv=(), **kw):
        super().__init__(rig, **kw)
        self.sq, self.mv = sq, mv
        for n in sq:
            self.base["s_" + n] = (1, 1, 1)
        for n in mv:
            self.base["t_" + n] = (0, 0, 0)

    def bake(self, name, frames):
        act = super().bake(name, frames)
        cb = act.layers[0].strips[0].channelbag(act.slots[0])

        def curves(path, a):
            for i in range(3):
                fc = cb.fcurves.new(path, index=i)
                fc.keyframe_points.add(len(a))
                fc.keyframe_points.foreach_set("co", np.stack([np.arange(len(a), dtype=np.float32), a[:, i]], 1).reshape(-1))
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
                fc.update()
        for n in self.sq:
            a = np.array([c.get("s_" + n, (1, 1, 1)) for c, _ in frames], np.float32)
            if np.abs(a - 1).max() > 1e-4:
                curves(f'pose.bones["{n}"].scale', np.maximum(a, 1e-3))
        for n in self.mv:
            a = np.array([self.rig.rest[n].T @ A._rfu(c.get("t_" + n, (0, 0, 0))) for c, _ in frames], np.float32)
            if np.abs(a).max() > 1e-5:
                curves(f'pose.bones["{n}"].location', a)
        return act


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.62)

    # ---- ก้อนหลัก: กองกว้างหย่อนยาน เอียงซ้าย มวลบนโน้มทับปาก
    b = S.Sculpt(TAR, voxel=0.0165, adapt=0.22, wsoft=0.05)
    b.add(S.ell((0, 0.10, 0.09), (0.55, 0.50, 0.13)), 0.08, "base")
    b.add(S.ell((0.00, 0.10, 0.24), (0.47, 0.41, 0.24)), 0.12, "base")
    b.add(S.ell((0.00, 0.14, 0.50), (0.42, 0.31, 0.24)), 0.12, "mid")
    b.add(S.ell((0.13, 0.10, 0.74), (0.27, 0.26, 0.19), (0, 16, 0)), 0.10, "top")
    b.add(S.ell((-0.17, 0.05, 0.64), (0.22, 0.25, 0.15), (0, -24, 0)), 0.08, "top")
    b.add(S.ell((0.05, -0.16, 0.66), (0.34, 0.21, 0.135), (-6, 4, 0)), 0.08, "lip")
    b.add(S.ell((0.02, -0.25, 0.195), (0.37, 0.21, 0.105), (4, 4, 0)), 0.10, "jaw")
    for x, y, r in ((-0.27, -0.33, 0.085), (0.02, -0.45, 0.080), (0.27, -0.34, 0.095)):                                     # คางหย่อนเป็นตุ่มไม่เท่ากัน
        b.add(S.ell((x, y, 0.15), (r, r * 0.8, r * 1.25)), 0.06, "jaw")
    for x, y, r in ((-0.22, -0.40, 0.16), (0.14, -0.46, 0.17), (0.38, -0.30, 0.13)):                                         # แอ่งเมือกแผ่ข้างหน้า
        b.add(S.ell((x, y, 0.018), (r, r * 0.8, 0.034)), 0.09, "base")
    # แขนขวายืดยาวศอกโก่ง มือแบะนิ้วยาว / แขนซ้ายเป็นตอสั้นหนา
    b.tube([(-0.30, 0.04, 0.40), (-0.50, 0.02, 0.49), (-0.67, -0.03, 0.46)], [0.13, 0.080, 0.058], "armR1", k=0.07, n=5)
    b.tube([(-0.67, -0.03, 0.46), (-0.73, -0.24, 0.31), (-0.74, -0.42, 0.12)], [0.060, 0.046, 0.050], "armR2", k=0.03, n=5)
    b.add(S.ell((-0.74, -0.49, 0.055), (0.075, 0.095, 0.045)), 0.03, "armR3")
    for x, y in ((-0.93, -0.60), (-0.83, -0.72), (-0.72, -0.75), (-0.61, -0.66)):
        b.tube([(-0.74 + (x + 0.74) * 0.3, -0.50, 0.055), (-0.74 + (x + 0.74) * 0.75, -0.50 + (y + 0.50) * 0.6, 0.065), (x, y, 0.012)], [0.030, 0.023, 0.009], "armR3", k=0.02, n=4)
    b.tube([(0.34, 0.0, 0.22), (0.52, -0.08, 0.25), (0.62, -0.18, 0.19), (0.67, -0.34, 0.07)], [0.13, 0.090, 0.070, 0.060], ["armL1", "armL2"], k=0.06, n=6)
    for x, y in ((0.80, -0.44), (0.70, -0.52), (0.59, -0.47)):
        b.add(S.cone((0.67, -0.35, 0.05), (x, y, 0.018), 0.045, 0.014), 0.025, "armL3")
    b.tube([(0, 0.36, 0.15), (0.05, 0.60, 0.08), (0.02, 0.78, 0.05), (-0.06, 0.95, 0.025)], [0.22, 0.14, 0.085, 0.030], ["tail1", "tail2"], k=0.08, n=8)
    for a, r0, r1, w in ((10, 0.44, 0.74, 0.075), (40, 0.46, 0.66, 0.060), (66, 0.46, 0.80, 0.080), (112, 0.46, 0.72, 0.070), (140, 0.48, 0.82, 0.085), (172, 0.46, 0.68, 0.070), (196, 0.44, 0.62, 0.055),
                         (238, 0.44, 0.76, 0.060), (262, 0.46, 0.70, 0.050), (292, 0.44, 0.80, 0.065), (318, 0.42, 0.66, 0.050)):      # เมือกสาดเป็นแฉกแหลมติดพื้น
        a = math.radians(a)
        d = S.v3((math.cos(a), math.sin(a) * 0.95, 0))
        b.add(S.cone(d * r0 + (0, 0.08, 0.035), d * r1 + (0, 0.08, 0.010), w, 0.010), 0.055, "base")
    # เมือกไหลเป็นสายลงข้างตัว
    for p0, p1, p2, r in (((0.36, 0.06, 0.62), (0.47, 0.08, 0.42), (0.50, 0.09, 0.24), 0.040), ((0.22, 0.34, 0.68), (0.27, 0.42, 0.48), (0.29, 0.48, 0.30), 0.042), ((-0.08, 0.36, 0.66), (-0.10, 0.44, 0.44), (-0.10, 0.50, 0.26), 0.046),
                          ((-0.34, 0.20, 0.56), (-0.42, 0.24, 0.40), (-0.46, 0.27, 0.22), 0.040)):
        b.tube([p0, p1, p2], [r * 0.7, r * 0.8, r * 1.25], ["top", "mid", "base"], k=0.030, n=5)
    # ปากฉีกเป็นแผล: มุมขวาฉีกสูงกว่ามุมซ้าย
    b.cut(S.ell((0.00, -0.40, 0.415), (0.40, 0.36, 0.125), (3, -7, 0)), 0.03)
    b.cut(S.ell((-0.33, -0.20, 0.485), (0.17, 0.15, 0.052), (0, 38, 24)), 0.025)
    b.cut(S.ell((0, -0.14, 0.41), (0.22, 0.15, 0.115)), 0.05)
    for x, w in ((-0.18, 0.05), (0.04, 0.045), (0.23, 0.05)):                                  # ริมฝีปากบนย้อยเป็นหยด
        q = lip_point(b, x, 0.415, True)
        if q is not None:
            b.add(S.cone(q + (0, 0.03, 0.03), q + (0, 0.01, -0.045), w, 0.018), 0.035, "lip")
    b.cut(S.halfspace((0, 0, 0.0), (0, 0, 1), 3), 0.008)

    def tint(V, N):                                                       # คราบน้ำมัน: ม่วง-เขียวหม่นไล่กัน ล่างมืด ในปากดำสนิท
        w = np.sin(V[:, 0] * 9 + V[:, 2] * 13 + 1.5 * np.sin(V[:, 1] * 8)) * 0.5 + 0.5
        c = np.stack([0.80 + 0.20 * w, 0.86 + 0.14 * (1 - w), 0.88 + 0.12 * w], 1)
        c *= (0.66 + 0.34 * np.clip(V[:, 2] / 0.40, 0, 1))[:, None]
        cav = np.minimum(S.ell((0.00, -0.40, 0.415), (0.40, 0.36, 0.125), (3, -7, 0)).fn(V), S.ell((0, -0.14, 0.41), (0.22, 0.15, 0.115)).fn(V))
        deep = np.clip((V[:, 1] + 0.36) / 0.14, 0, 1) * (cav < 0.022)
        return c * (1 - 0.9 * deep)[:, None]

    sculpt_chunk(m, b, 2150, tint)

    # ---- ตาเรืองผุดกระจาย (หน้า 8 หลัง 3) ขนาดไม่เท่ากัน
    for p, r, bn, roll, sq in (((0.20, -0.36, 0.72), 0.050, "lip", 12, 0.62), ((0.33, -0.24, 0.80), 0.030, "top", -30, 0.7), ((0.07, -0.34, 0.80), 0.027, "lip", 60, 0.7), ((0.31, -0.34, 0.62), 0.024, "lip", 80, 0.8),
                               ((-0.20, -0.34, 0.70), 0.034, "lip", -24, 0.55), ((-0.31, -0.20, 0.70), 0.022, "top", 20, 0.8), ((0.30, -0.42, 0.20), 0.026, "jaw", -10, 0.6), ((-0.36, -0.36, 0.16), 0.020, "jaw", 40, 0.8),
                               ((0.30, 0.36, 0.60), 0.034, "mid", 20, 0.6), ((-0.20, 0.42, 0.58), 0.026, "mid", -40, 0.7), ((0.05, 0.50, 0.36), 0.021, "base", 70, 0.8)):
        eyeball(m, b, p, r, bn, roll, sq)
    # ตาดวงใหญ่ในคอ
    m.add(eye_chunk(0.092, 0.74, 9, 0.17).xform(S.basis_from_dir((0, -1, 0.05)), (0.0, -0.045, 0.41)), bone="eye")

    # ---- ฟันเศษแก้ว
    up = [(-0.33, 0.055), (-0.27, 0.090), (-0.205, 0.060), (-0.135, 0.125), (-0.075, 0.075), (-0.01, 0.105), (0.075, 0.140), (0.145, 0.070), (0.20, 0.110), (0.275, 0.080), (0.33, 0.050)]
    lo = [(-0.29, 0.060), (-0.215, 0.105), (-0.15, 0.070), (-0.05, 0.120), (0.025, 0.065), (0.11, 0.090), (0.19, 0.125), (0.26, 0.070)]
    for k, (row, top) in enumerate(((up, True), (lo, False))):
        for i, (x, l) in enumerate(row):
            q = lip_point(b, x, 0.415 - x * 0.12, top)
            if q is None:
                continue
            sg = -1 if top else 1
            slot = GREEN if (i + k) % 5 == 2 else GLASS
            R = S.basis_from_dir((x * 0.35 * (1 if top else 0.6) + 0.10 * math.sin(i * 2.7), 0.16 * math.sin(i * 1.9) + (0.10 if top else -0.05), sg), up=(0, 1, 0))
            m.add(shard(l, 0.021 + l * 0.11, slot, 10 * k + i).xform(R, q + S.v3((0, 0.028, -sg * 0.016))), bone="lip" if top else "jaw")
    # เส้นเมือกยืดระหว่างริมฝีปาก
    for x0, x1, r in ((-0.24, -0.20, 0.010), (0.10, 0.07, 0.008), (0.245, 0.225, 0.011)):
        a, c = lip_point(b, x0, 0.415, True), lip_point(b, x1, 0.415, False)
        if a is None or c is None:
            continue
        a, c = a + (0, 0.05, 0.02), c + (0, 0.05, -0.02)
        ch = S.pipe([a, (a + c) / 2 + (0.01, 0.02, 0), c], [r * 1.9, r * 0.8, r * 0.7, r * 1.7], TAR, 5, 6)
        t = np.clip((a[2] - ch.v[:, 2]) / max(a[2] - c[2], 1e-4), 0, 1).astype(np.float32)
        ch.w = {"lip": 1 - t, "jaw": t}
        m.chunks.append(ch)

    junk(m, b)
    ob = m.build(rig)
    if ob.data.validate(verbose=True):
        print("เมชมีหน้าเสีย")
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=1.0, radius=0.55, eye=0.62, walkSpeed=1.4, attacks=dict(
        attack1=dict(dur=1.1, hit=[0.60], shape="leap", range=2.6, radius=0.9),
        attack2=dict(dur=1.0, hit=[0.50], shape="projectile", speed=9, count=1, spread=0, range=11))))
    print(NAME, "tris", ob["tris"], "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


def junk(m, b):
    """ซากตลาดที่กลืนไว้บนหลัง"""
    # เก้าอี้พลาสติกแดงหงาย ขาชี้ฟ้าเหมือนมงกุฎหัก (ขาหนึ่งหักครึ่ง)
    Rs = S.rot_xyz((-34, 22, 24))
    at = S.v3((0.13, 0.21, 0.850))
    put = lambda ch: ch.xform(Rs, at)
    m.add(put(S.bbox((0, 0, 0), (0.135, 0.135, 0.020), 3, 0.014)), bone="stool")
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        L = 0.11 if i == 2 else 0.235
        k = L / 0.235
        a, w0, w1, q = 0.118, 0.062, 0.062 - 0.034 * k, 0.118 + 0.030 * k
        V = [(x * a, y * a, 0.01), (x * (a - w0), y * a, 0.01), (x * (a - 0.02), y * (a - 0.02), 0.01), (x * a, y * (a - w0), 0.01),
             (x * q, y * q, L), (x * (q - w1), y * q, L - 0.02 * (1 - k)), (x * (q - 0.016), y * (q - 0.016), L), (x * q, y * (q - w1), L + 0.03 * (1 - k))]
        F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
        m.add(put(S._orient(S.Chunk(V, F, 3, None, 30))), bone="stool")                       # ขาเป็นฉากตัวแอลแบบพลาสติกฉีด
    for a, c in (((-0.128, -0.128, 0.10), (0.128, -0.128, 0.10)), ((-0.128, -0.128, 0.10), (-0.128, 0.128, 0.10))):
        m.add(put(S.bbox((S.v3(a) + S.v3(c)) / 2, tuple(np.abs(S.v3(c) - S.v3(a)) / 2 + S.v3((0.006, 0.006, 0.011))), 5)), bone="stool")
    # ไม้เสียบกับลูกชิ้นค้าง ปักเฉียงเป็นหนาม
    for i, (p, d, L) in enumerate((((-0.22, 0.24, 0.62), (-0.55, 0.50, 0.75), 0.42), ((-0.16, 0.30, 0.60), (-0.30, 0.75, 0.70), 0.36), ((-0.27, 0.16, 0.60), (-0.85, 0.30, 0.60), 0.32), ((-0.10, 0.22, 0.70), (-0.18, 0.40, 1.0), 0.30))):
        d = S.norm(S.v3(d))
        m.add(S.pipe([S.v3(p), S.v3(p) + d * L], (0.0085, 0.004), 4, 4), bone="top")
        if i < 2:
            for t in (0.52, 0.70):
                m.add(S.lathe([(0.0, -0.030), (0.030, -0.008), (0.028, 0.014), (0.0, 0.030)], 2 if t < 0.6 else 5, 6, S.v3(p) + d * L * t, axis=d), bone="top")
    # ขวดคอหัก
    m.add(S.lathe([(0.044, 0.0), (0.046, 0.12), (0.020, 0.17), (0.018, 0.225), (0.010, 0.215)], GREEN, 7, (0.33, 0.24, 0.50), axis=(0.80, 0.45, 0.42)), bone="mid")
    # กระป๋องบุบ
    m.add(S.lathe([(0.034, 0.0), (0.040, 0.008), (0.031, 0.055), (0.040, 0.105), (0.034, 0.112)], TIN, 7, (-0.36, 0.30, 0.30), axis=(-0.75, 0.55, 0.35)), bone="base")
    # ผ้าใบแผงลอยพาดหลังบานออกเป็นพัด จีบตามริ้วสี ชายขาดแหลมไม่เท่ากัน ปลายชุ่มเมือกจนดำ
    P = S.catmull([(0.04, 0.28, 0.88), (0.01, 0.42, 0.66), (-0.02, 0.52, 0.44), (-0.03, 0.60, 0.26)], 6)
    wd = np.interp(np.arange(6), [0, 1, 5], [0.040, 0.066, 0.098])
    N = 6
    for s in range(N):
        end = (4, 6, 5, 6, 4, 5)[s]
        V, F = [], []
        for i in range(end):
            for e in (s, s + 1):
                w = wd[i]
                if i == end - 1:
                    e = s + 0.5 + (e - s - 0.5) * 0.3
                g, n = snap(b, P[i] + S.v3(((e - N / 2) * w, -abs(e - N / 2) * w * 0.45, 0)), 10)
                V.append(g + n * (0.010 + 0.026 * abs(e - round(e / 2) * 2)))
        for i in range(end - 1):
            F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        ch = S.Chunk(V, F, 3 if s % 2 else 4, None, 25)
        if (S._vnormals(ch.v, ch.f) @ S.v3((0, 0.8, 0.6))).mean() < 0:
            ch.f = [tuple(reversed(f)) for f in ch.f]
        ch.c = ch.c * np.clip(1.05 - 0.75 * np.repeat(np.arange(end) / (end - 1), 2) ** 1.6, 0.2, 1)[:, None].astype(np.float32)
        m.add(ch, bone=None, auto=True)


def animate(rig):
    r = Goo(rig, sq=("base", "mid", "top", "eye"), mv=("mid", "top", "eye"), spine=["base", "mid"], legs={"AR": ("armR1", "armR2", "armR3"), "AL": ("armL1", "armL2", "armL3")},
            neck=["top", "lip"], jaw="jaw", tail=["tail1", "tail2"])
    K, sin, pi = A.K, math.sin, math.pi
    # ปากหรี่ ตาในคอปรือ
    B = dict(neck=(0, 4, 0), head=(0, 3, 0), jaw=(-5,), s_eye=(0.9, 1, 0.55), AR=(0, 0, 0, 0), AL=(0, 0, 0, 0))

    def idle(p):
        a = 2 * pi * p
        s, c = sin(a), math.cos(a)
        return dict(B, brot=(2 * c, 0, 1.5 * s), chest=(0, -2 * s, 2 * c), neck=(5 * c, 4 + 3 * s, 3 * s), head=(0, 3 + 4 * sin(a - 0.8), 3 * c), jaw=(-5 + 5 * sin(a - 0.5),), wave=(16, 3, p),
                    s_mid=(1 + 0.035 * s, 1 - 0.045 * s, 1 + 0.035 * s), s_top=(1 - 0.03 * c, 1 + 0.05 * c, 1 - 0.03 * c), s_eye=(0.9, 1, 0.55 + 0.30 * max(0, sin(2 * a)) ** 2), fk={"@stool": (4 * c, 3 * sin(a - 1), 4 * s)})
    r.func("idle", 2.0, idle)

    def move(p):                                                          # คว้า-ลาก: แขนขวายาวเอื้อมปัก ลากมวลทั้งก้อนตาม แขนซ้ายสั้นค้ำสลับ
        a = 2 * pi * p
        R, L = A.step(p % 1, 0.50, 0.24, 0.50, 20), A.step((p + 0.46) % 1, 0.24, 0.10, 0.24, 10)
        s, c = sin(a), math.cos(a)
        surge = sin(a - 0.5)                                              # ช่วงดึง = ยืดไปข้างหน้า แล้วกองทับตัวเอง
        return dict(B, AR=(R[0], R[1] - 0.05, R[2], R[3]), AL=(L[0], L[1] - 0.02, L[2], L[3]), body=(0.03 * c, 0.05 * surge, 0.02 * s), brot=(-9 * c, 3 * surge, 5 * s), chest=(-6 * c, 6 * surge, 4 * s),
                    neck=(6 * c, 8 + 9 * sin(a - 1.0), 6 * s), head=(0, 4 + 10 * sin(a - 1.5), 0), jaw=(-6 + 10 * sin(a - 1.1),), wave=(24, 5, p), tail=(10 * c, 0),
                    s_mid=(1 - 0.07 * surge, 1 + 0.09 * surge, 1 + 0.02 * surge), s_top=(1 + 0.05 * surge, 1 - 0.07 * surge, 1 + 0.05 * surge), s_eye=(0.9, 1, 0.6), fk={"@stool": (8 * c, 8 * sin(a - 1.4), 6 * s)})
    r.func("move", 0.70, move)

    # กระโดดงับ: หมอบแผ่ เบิกตาในคอ -> พุ่งยืด ปากอ้าสุด -> งับปิดทับ -> เด้ง
    crouch = dict(body=(0, -0.12, -0.05), brot=(0, -9, 0), chest=(0, -8, 0), neck=(0, -14, 0), head=(0, -14, 0), jaw=(8,), s_base=(1.10, 0.88, 1.06), s_mid=(1.16, 0.76, 1.14), s_top=(1.05, 0.95, 1.05), s_eye=(1.3, 1, 1.45),
                  AR=(0.02, 0.16, 0, 0), AL=(0, 0.03, 0, 0), tail=(0, 14))
    r.clip("attack1", [
        K(0, base=B), K(0.30, "out", base=crouch, fk={"@stool": (0, -14, 0)}),
        K(0.45, "lin", body=(0, -0.15, -0.07), chest=(0, -11, 0), head=(0, -18, 0), jaw=(12,), s_mid=(1.20, 0.72, 1.17), s_eye=(1.35, 1, 1.6)),
        K(0.55, "in", root=(0, 0.50, 0.20), body=(0, 0.06, 0.03), brot=(0, 10, 0), chest=(0, 6, 0), neck=(0, -8, 0), head=(0, -30, 0), jaw=(26,), s_base=(0.94, 1.12, 1.0), s_mid=(0.88, 1.22, 0.98), s_top=(0.96, 1.08, 1.06), AR=(0.08, 0.12, 0.18, 30), AL=(-0.02, 0.04, 0.12, 30), tail=(0, -26), fk={"@stool": (0, -26, 0)}),
        K(0.62, "in", root=(0, 0.60, 0.0), body=(0, 0.10, -0.05), brot=(0, 15, 0), chest=(0, 12, 0), neck=(0, 20, 0), head=(0, 16, 0), jaw=(-14,), s_base=(1.12, 0.84, 1.08), s_mid=(1.18, 0.74, 1.14), s_top=(1.10, 0.86, 1.08), s_eye=(1, 1, 0.15), AR=(-0.06, 0.02, 0, 0), AL=(0.04, 0.02, 0, 0), tail=(0, 10), fk={"@stool": (10, 34, 0)}),
        K(0.74, "out", root=(0, 0.54, 0.0), body=(0, 0.02, 0.0), brot=(7, 4, 0), chest=(8, 2, 0), neck=(12, 10, 6), head=(0, 10, 0), jaw=(-12,), s_base=(0.98, 1.04, 0.98), s_mid=(0.95, 1.10, 0.96), s_top=(0.96, 1.06, 0.98), fk={"@stool": (-8, -16, 0)}),
        K(1.10, "io", base=dict(B, root=(0, 0, 0), body=(0, 0, 0), brot=(0, 0, 0), chest=(0, 0, 0), s_base=(1, 1, 1), s_mid=(1, 1, 1), s_top=(1, 1, 1), tail=(0, 0)), fk={"@stool": (0, 0, 0)})])
    # พ่นเมือก: อมจนป่องหงายหลัง ปากเม้ม -> สะบัดคายออก ตัวยุบถีบหลัง
    Z = dict(B, root=(0, 0, 0), body=(0, 0, 0), brot=(0, 0, 0), chest=(0, 0, 0), s_base=(1, 1, 1), s_mid=(1, 1, 1), s_top=(1, 1, 1), t_mid=(0, 0, 0), t_top=(0, 0, 0), t_eye=(0, 0, 0), tail=(0, 0))
    r.clip("attack2", [
        K(0, base=B),
        K(0.28, "out", body=(0, -0.09, 0.02), brot=(0, -7, 0), chest=(0, -8, 0), neck=(0, 14, 0), head=(0, 18, 0), jaw=(-20,), s_base=(0.94, 1.05, 0.94), s_mid=(1.14, 1.04, 1.20), s_top=(1.10, 1.04, 1.10), s_eye=(0.8, 1, 0.1), AR=(0, 0.06, 0, 0), tail=(0, 10), fk={"@stool": (0, -12, 0)}),
        K(0.42, "lin", body=(0, -0.13, 0.03), brot=(0, -10, 0), chest=(0, -11, 0), jaw=(-23,), s_mid=(1.22, 1.06, 1.28), s_top=(1.16, 1.06, 1.16)),
        K(0.50, "in", body=(0, 0.13, 0.05), brot=(0, 4, 0), chest=(0, 10, 0), neck=(0, 0, 0), head=(0, -30, 0), jaw=(15,), s_base=(1.02, 0.98, 1.02), s_mid=(0.92, 0.96, 0.98), s_top=(0.90, 1.0, 1.08), s_eye=(1.25, 1, 1.4), t_eye=(0, 0.06, 0), fk={"@stool": (0, 26, 0)}),
        K(0.62, "out", body=(0, -0.05, -0.03), brot=(0, -2, 0), chest=(0, -2, 0), neck=(0, -6, 0), head=(0, -20, 0), jaw=(14,), s_mid=(1.10, 0.86, 1.06), s_top=(1.04, 0.94, 1.02), t_eye=(0, 0, 0), fk={"@stool": (0, -14, 0)}),
        K(1.00, "io", base=Z, fk={"@stool": (0, 0, 0)})])
    r.clip("hit", [
        K(0, base=B),
        K(0.07, "out", body=(0.02, -0.12, -0.03), brot=(-14, -14, 8), chest=(-10, -12, 6), neck=(-14, -18, 0), head=(0, -20, 0), jaw=(16,), s_mid=(1.14, 0.80, 0.94), s_top=(0.92, 1.12, 0.94), s_eye=(1.2, 1, 1.3), fk={"@stool": (16, -30, 0)}),
        K(0.18, "io", body=(0, 0.02, 0), brot=(5, 4, -3), chest=(4, 4, 0), neck=(6, 12, 0), head=(0, 10, 0), jaw=(-6,), s_mid=(0.95, 1.07, 1.02), s_top=(1.04, 0.95, 1.02), fk={"@stool": (-6, 14, 0)}),
        K(0.36, "io", base=dict(B, body=(0, 0, 0), brot=(0, 0, 0), chest=(0, 0, 0), s_mid=(1, 1, 1), s_top=(1, 1, 1)), fk={"@stool": (0, 0, 0)})])
    # ตาย: ยืดพรวดขึ้นอ้าปาก แล้วยวบจมหายลงแอ่งของตัวเอง เหลือสันหลังกับเก้าอี้ล้มคาอยู่
    r.clip("death", [
        K(0, base=Z),
        K(0.18, "out", body=(0, -0.05, 0.03), brot=(6, -8, 0), neck=(10, -20, 8), head=(0, -26, 0), jaw=(26,), s_base=(0.92, 1.10, 0.92), s_mid=(0.84, 1.26, 0.86), s_top=(0.92, 1.10, 0.94), s_eye=(1.2, 1, 1.4), AR=(0.05, 0.05, 0.16, 20), fk={"@stool": (0, -20, 0)}),
        K(0.46, "in", body=(0, 0.02, -0.02), brot=(0, 2, 4), chest=(0, 0, 0), neck=(4, 10, 8), head=(0, 10, 0), jaw=(-8,), s_base=(1.22, 0.78, 1.18), s_mid=(1.08, 0.84, 1.06), s_top=(1.0, 0.96, 1.0), t_mid=(0, 0, -0.20), t_top=(0, 0, -0.17), s_eye=(0.7, 1, 0.05), AR=(-0.10, 0.10, 0, 0), AL=(0.08, 0.03, 0, 0), fk={"@stool": (14, 26, 20)}),
        K(0.58, "out", t_mid=(0, 0, -0.16), t_top=(0, 0, -0.13), s_base=(1.18, 0.84, 1.14), fk={"@stool": (18, 18, 28)}),
        K(0.95, "io", body=(0, 0.02, -0.05), s_base=(1.30, 0.72, 1.26), t_mid=(0, 0, -0.24), t_top=(0, 0, -0.24), neck=(4, 14, 14), fk={"@stool": (22, 22, 40)})])
    # เกิด: มือยาวโผล่ตบขอบพื้นก่อน แล้วลากมวลทั้งก้อนปูดขึ้นมา สะบัดอ้าปาก
    r.clip("spawn", [
        K(0, base=dict(Z, body=(0, 0.04, -0.92), AR=(0.06, 0.05, -0.45, 40), neck=(0, 16, 0), head=(0, 10, 0), tail=(0, -30))),
        K(0.16, "out", AR=(0.02, 0.06, 0.20, 40), body=(0.02, 0.04, -0.78)),
        K(0.24, "in", AR=(0, 0.04, 0, 0)),
        K(0.34, "io", body=(0.02, 0.02, -0.72), brot=(0, 6, -6)),
        K(0.60, "out", base=dict(Z, body=(0, 0, 0.03), brot=(0, -6, 0), neck=(0, -18, 0), head=(0, -24, 0), jaw=(20,), s_base=(0.95, 1.06, 0.95), s_mid=(0.88, 1.18, 0.90), s_top=(0.94, 1.08, 0.96), s_eye=(1.25, 1, 1.4)), fk={"@stool": (0, -18, 0)}),
        K(0.74, "io", body=(0, 0, -0.02), neck=(0, 12, 0), head=(0, 10, 0), jaw=(-10,), s_base=(1.05, 0.94, 1.04), s_mid=(1.07, 0.90, 1.06), s_top=(1.03, 0.95, 1.02), brot=(0, 2, 0), fk={"@stool": (0, 14, 0)}),
        K(0.92, "io", base=Z, fk={"@stool": (0, 0, 0)})])
    return r


build()
