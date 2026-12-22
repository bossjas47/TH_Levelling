"""ยักษ์เสาเข็ม (บอสแรงค์ C) - ปั้นจั่นตอกเสาเข็มที่ลุกขึ้นยืนแล้วยังทำงานเดิมต่อ
แขนขวาคือโครงตอกเข็มทั้งต้น (ลูกตุ้มวิ่งขึ้นลงรางจริง เข็มปลายสว่านพุ่งออกได้) แขนซ้ายคือบูมรถขุดกับบุ้งกี๋เขี้ยวเหล็ก
อกเป็นเตาหลอมม่วงมีบานเหล็กเปิดปิด หัวเป็นห้องคนขับหน้ายักษ์ เขี้ยวเหล็กโง้ง สลิงทั้งม้วนเป็นเส้นผม บูมสานหักพาดหลัง เท้าเป็นตีนตะขาบ"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix  # noqa: E402
import golem as G  # noqa: E402
from commuter import (A, A_unit, M, S, Sway, TAU, skin, smooth)  # noqa: E402
from railguard import Guard  # noqa: E402
from tigerman import tuft  # noqa: E402

NAME = "pilecolossus"
PAL = {0: "#474556", 1: "#2d2b38", 2: "#605c68", 3: "#7b4a35", 4: "#a88038", 5: "#17151d", 6: "#847e8a", 7: "#565266", 8: "#3a2c2c",
       20: "#b4b8c8", 21: "#4d4f62", 22: "#7a5a34", 23: "#c9cbd6", 24: "#c77dff", 25: "#9350f2", 26: "#ecd0ff", 27: "#6430c4", 28: "#3b2168"}

V3 = lambda *a: np.array(a, float)
WZ = 1.78                                              # ความสูงข้อมือในท่าพัก
MX, RY = -2.24, -0.47                                  # แกนโครงตอก (x) และแกนลูกตุ้ม/เข็ม (y)
FC = V3(0, -0.90, 3.94)                                # ใจกลางเตา

BONES = {
    "root": (None, (0, 0, 0), (0, 0.5, 0)),
    "hips": ("root", (0, 0.10, 2.32), (0, 0.10, 2.70)),
    "spine": ("hips", (0, 0.10, 2.80), (0, 0.08, 3.12)),
    "chest": ("spine", (0, 0.08, 3.20), (0, 0.0, 4.50)),
    "neck": ("chest", (0, -0.46, 4.78), (0, -0.66, 4.96)),
    "head": ("neck", (0, -0.66, 4.96), (0, -0.72, 5.72)),
    "jaw": ("head", (0, -0.66, 5.02), (0, -1.12, 4.96)),
    "eyes": ("head", (0, -1.12, 5.32), (0, -1.32, 5.32)),
    "core": ("chest", (0, -0.80, 3.94), (0, -1.10, 3.94)),
    "core2": ("chest", (0, -0.80, 3.94), (0, -1.10, 3.94)),
    "door.L": ("chest", (0.51, -1.03, 3.94), (0.51, -1.03, 4.34)),
    "door.R": ("chest", (-0.51, -1.03, 3.94), (-0.51, -1.03, 4.34)),
    "jib": ("chest", (0.80, 0.70, 4.66), (1.30, 1.66, 6.56)),
    "paul.L": ("chest", (1.10, 0.05, 4.62), (1.90, 0.05, 4.80)),
    "paul.R": ("chest", (-1.10, 0.05, 4.62), (-1.90, 0.05, 4.80)),
}
for _s, _x in ((".L", 1), (".R", -1)):
    BONES["shoulder" + _s] = ("chest", (0.55 * _x, 0.05, 4.42), (1.50 * _x, 0.05, 4.44))
    BONES["upperarm" + _s] = ("shoulder" + _s, (1.62 * _x, 0.05, 4.40), (1.72 * _x, 0.10, 3.08))
    BONES["forearm" + _s] = ("upperarm" + _s, (1.72 * _x, 0.10, 3.08), (1.74 * _x, 0.0, WZ))
    BONES["hand" + _s] = ("forearm" + _s, (1.74 * _x, 0.0, WZ), (1.74 * _x, 0.0, WZ - 0.50))
    BONES["grip" + _s] = ("hand" + _s, (1.74 * _x, 0.0, WZ - 0.02), (1.74 * _x, -0.40, WZ - 0.02))
    BONES["thigh" + _s] = ("hips", (0.64 * _x, 0.10, 2.24), (0.80 * _x, -0.06, 1.40))
    BONES["shin" + _s] = ("thigh" + _s, (0.80 * _x, -0.06, 1.40), (0.84 * _x, 0.12, 0.62))
    BONES["foot" + _s] = ("shin" + _s, (0.84 * _x, 0.12, 0.62), (0.84 * _x, -0.96, 0.10))
BONES["prop.ram"] = ("hand.R", (MX, RY, WZ + 0.10), (MX, RY, WZ + 0.70))
BONES["prop.pile"] = ("hand.R", (MX, RY, WZ - 0.60), (MX, RY, WZ - 1.40))
HAIR = {"ha": [(-0.40, -0.12, 5.66), (-0.92, 0.72, 5.08), (-1.16, 1.36, 4.26), (-1.20, 1.46, 3.24)],
        "hb": [(-0.26, 0.02, 5.78), (-0.44, 1.02, 5.12), (-0.56, 1.62, 4.20), (-0.58, 1.70, 3.08)],
        "hc": [(0.0, 0.06, 5.82), (0.0, 1.12, 5.14), (0.0, 1.70, 4.20), (0.0, 1.78, 2.96)],
        "hd": [(0.26, 0.02, 5.78), (0.44, 1.02, 5.12), (0.56, 1.62, 4.20), (0.58, 1.70, 3.08)],
        "he": [(0.40, -0.12, 5.66), (0.92, 0.72, 5.08), (1.16, 1.36, 4.26), (1.20, 1.46, 3.24)]}
for _k, _p in HAIR.items():
    for _i in range(3):
        BONES[f"{_k}{_i + 1}"] = ("head" if _i == 0 else f"{_k}{_i}", _p[_i], _p[_i + 1])
JT = V3(1.30, 1.66, 6.56)                               # ปลายบูม
BONES["hk1"] = ("jib", tuple(JT), tuple(JT + (0.02, 0.06, -0.80)))
BONES["hk2"] = ("hk1", tuple(JT + (0.02, 0.06, -0.80)), tuple(JT + (0.02, 0.08, -1.55)))


# ================================================================ ชิ้นงานเหล็ก
def tower(rings, slot, fs=None, caps=(True, True), angle=22):
    """ก้อนเหลี่ยมลบมุมซ้อนวงตามแกน z: rings = [(z, ครึ่งกว้าง x, ครึ่งกว้าง y, ลบมุม, กลาง y, กลาง x)]  fs = ช่องสีต่อช่วง (เลขเดียวหรือ 8 ด้าน)
    ลำดับด้าน: 0 มุมหน้า-ซ้าย 1 ซ้าย(+x) 2 มุมหลัง 3 หลัง 4 มุมหลัง 5 ขวา(-x) 6 มุมหน้า 7 หน้า(-y)"""
    V, F, FS = [], [], []
    for z, hx, hy, c, *o in rings:
        oy, ox = (list(o) + [0, 0])[:2]
        V += [(ox + x, oy + y, z) for x, y in ((hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c), (-hx + c, -hy))]
    for r in range(len(rings) - 1):
        s = fs[r] if fs else slot
        for j in range(8):
            k = (j + 1) % 8
            F.append((r * 8 + j, r * 8 + k, r * 8 + 8 + k, r * 8 + 8 + j))
            FS.append(s[j] if hasattr(s, "__len__") else s)
    if caps[0]:
        F.append(tuple(range(7, -1, -1)))
        FS.append(slot)
    if caps[1]:
        F.append(tuple(range(len(V) - 8, len(V))))
        FS.append(slot)
    return S.Chunk(V, F, slot, None, angle, fslot=FS)


def beam(p, q, w, t, slot, up=(0, 0, 1), caps=False):
    """เหล็กเส้นเหลี่ยมจาก p ไป q (เปิดหัวท้าย เบาที่สุด)"""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = A_unit(q - p)
    x = np.cross(d, np.asarray(up, float))
    x = A_unit(x if np.linalg.norm(x) > 1e-3 else np.cross(d, (0, 1.0, 0)))
    y = np.cross(x, d)
    V = [c + x * a * w + y * b * t for c in (p, q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    F = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + ([(3, 2, 1, 0), (4, 5, 6, 7)] if caps else [])
    ch = S.Chunk(V, F, slot, None, 20)
    n = S._vnormals(ch.v, ch.f)
    return ch if float((n * (ch.v - ch.v.mean(0))).sum()) > 0 else S.Chunk(V, [f[::-1] for f in F], slot, None, 20)


def disc(c, ax, r, h, slot, seg=10, rim=None, hub=None, b=0.18):
    """จานกลม/สลักข้อต่อ แกน ax  rim = ช่องสีขอบ  hub = (รัศมี, สูง, ช่องสี)"""
    e = min(r, h) * b
    out = [S.lathe([(0.0, -h / 2), (r - e, -h / 2), (r, -h / 2 + e), (r, h / 2 - e), (r - e, h / 2), (0.0, h / 2)], slot, seg, tuple(c), axis=tuple(ax), fslots=[slot, rim or slot, rim or slot, rim or slot, slot], angle=30)]
    if hub:
        for s in (1, -1):
            a = np.asarray(ax, float) * s
            out.append(S.lathe([(hub[0], 0.0), (hub[0] * 0.8, hub[1]), (0.0, hub[1])], hub[2], 6, tuple(np.asarray(c, float) + a * h / 2), axis=tuple(a), angle=25))
    return out


def piston(p, q, r, k=0.56, slots=(21, 20), seg=8):
    p, q = np.asarray(p, float), np.asarray(q, float)
    m = p + (q - p) * k
    d = A_unit(q - p)
    return [S.pipe([tuple(p), tuple(m)], r, slots[0], seg, 2), S.pipe([tuple(m - d * 0.05), tuple(m + d * 0.06)], r * 1.22, 1, seg, 2), S.pipe([tuple(m), tuple(q)], r * 0.58, slots[1], 6, 2)]


def truss(a, b, n, w, slot, dslot=None, sides=(0, 1, 2, 3), ring=True):
    """โครงถักสี่เสา: a, b = มุมสี่จุดหัว/ท้าย (วนรอบ)  n = จำนวนชอง  sides = หน้าที่มีเหล็กทแยง"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = [beam(a[i], b[i], w, w, slot, up=a[i] - a[(i + 1) % 4]) for i in range(4)]
    P = lambda i, t: a[i % 4] * (1 - t) + b[i % 4] * t
    for i in sides:
        nr = np.cross(b[i] - a[i], a[(i + 1) % 4] - a[i])
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            p, q = (P(i, t0), P(i + 1, t1)) if k % 2 == 0 else (P(i + 1, t0), P(i, t1))
            out.append(beam(p, q, w * 0.62, w * 0.34, dslot or slot, up=nr))
            if ring and k:
                out.append(beam(P(i, t0), P(i + 1, t0), w * 0.62, w * 0.34, dslot or slot, up=nr))
    return out


def bolts(pts, n, r=0.032, slot=21):
    """หัวน็อตหกเหลี่ยมเตี้ย"""
    n = A_unit(np.asarray(n, float))
    R = S.basis_from_dir(n, (0.3, 0.2, 1))
    return [S.lathe([(r, 0.0), (r * 0.72, r * 0.62), (0.0, r * 0.62)], slot, 5, tuple(p), axis=tuple(n), angle=25) for p in pts]


def plate(shapes, c, u, v, off=0.0):
    """ลายแบนบนระนาบ: shapes = [(จุด 2 มิติ, ช่องสี)]  c จุดกลาง  u ขวา  v ขึ้น  ด้านหน้า = u x v"""
    c, u, v = np.asarray(c, float), A_unit(np.asarray(u, float)), np.asarray(v, float)
    v = A_unit(v - u * float(u @ v))
    n = np.cross(u, v)
    V, F, fs = [], [], []
    for pts, sl in shapes:
        a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if abs(a) < 1e-9:
            continue
        pts = pts if a > 0 else pts[::-1]
        F.append(tuple(range(len(V), len(V) + len(pts))))
        V += [c + u * x + v * y + n * off for x, y in pts]
        fs.append(sl)
    return S.Chunk(V, F, fs[0], None, 5, fslot=fs)


def rect(x0, y0, x1, y1, slot):
    return ([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], slot)


def rope(pts, r, bones=None, n=10, slots=(21, 5), seg=4, k0=0.0):
    """ลวดสลิงตีเกลียว: สีสองช่องไล่เป็นเกลียวรอบเส้น"""
    ch = S.pipe(pts, r, slots[0], seg, n, cap=False)
    ch.fslot = [slots[0] if (i % seg + i // seg) % seg < seg - 2 + (seg < 5) * 0.5 else slots[1] for i in range(len(ch.f))]
    if bones:
        P = S.catmull(pts, 120)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        t = np.array([L[np.argmin(((P - v) ** 2).sum(1))] / L[-1] for v in ch.v])
        ch.w = S._chain_weights(np.clip((t - k0) / (1 - k0), 0, 1), bones)
    return ch


def hook(p, L, slot=23, bone=None, yaw=0.0):
    """ตะขอเครน: ก้านหมุน + ตัวขอโค้งปลายแหลม ห้อยลงจาก p"""
    a = math.radians(yaw)
    f = lambda x, z: tuple(np.asarray(p, float) + (x * math.cos(a) * L, x * math.sin(a) * L, z * L))
    pts = [f(0, -0.10), f(0.02, -0.34), f(0.20, -0.56), f(0.18, -0.86), f(-0.10, -0.98), f(-0.30, -0.80), f(-0.34, -0.58)]
    r = np.array([0.070, 0.085, 0.105, 0.120, 0.105, 0.070, 0.012]) * L
    return S.pipe(pts, list(np.interp(np.linspace(0, 1, 11), np.linspace(0, 1, 7), r)), slot, 5, 11)


class Mech(G.Model):
    """Model ของ golem (เงาอมจากกล่องตัวแทน ชิ้นเรืองไม่โดนเงา) + รวมชิ้นย่อยก่อนคิดน้ำหนัก/เงา"""

    def put(self, chs, bone=None, mir=False, lit=False):
        for c in (chs if isinstance(chs, (list, tuple)) else [chs]):
            (self.glow if lit else self.add)(c, bone, mir) if c.w is None else (self.glow if lit else self.add)(c)
        return self

    def prox(self, c, half, rot=None, mir=False):
        R = (S.rot_xyz(rot) if rot is not None else np.eye(3)).astype(np.float32)
        for sx in ((1, -1) if mir else (1,)):
            t, h = S.v3((c[0] * sx, c[1], c[2])), S.v3(half) * 0.97

            def fn(P, t=t, h=h, R=R):
                q = np.abs((P - t) @ R) - h
                return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0)

            e = np.abs(R) @ h
            self.proxy.items.append((S.Prim(fn, t - e, t + e), 0.0, "+", None))
        return self

    def build(self, rig=None, **kw):
        lit = {id(c) for c in self.lit}
        g = {}
        for ch in self.chunks:
            g.setdefault((ch.angle if ch.n is None else -1, ch.w is None, id(ch) in lit), []).append(ch)
        self.chunks, self.lit = [], []
        for (_, auto, li), cs in g.items():
            off, F, fs = 0, [], []
            total = sum(len(c.v) for c in cs)
            W = None if auto else {}
            for c in cs:
                F += [tuple(int(i) + off for i in f) for f in c.f]
                fs += list(c.fslot) if c.fslot else [c.slot] * len(c.f)
                for b, a in (c.w or {}).items():
                    W.setdefault(b, np.zeros(total, np.float32))[off:off + len(c.v)] = a
                off += len(c.v)
            ch = S.Chunk(np.concatenate([c.v for c in cs]), F, 0, None if cs[0].n is None else np.concatenate([c.n for c in cs]), cs[0].angle, np.concatenate([c.c for c in cs]), W, fs)
            self.chunks.append(ch)
            if li:
                self.lit.append(ch)
        return M.Model.build(self, rig, **kw)


# ================================================================ ลำตัว
def torso(m):
    # เชิงกราน + แผ่นหน้ากันกระแทก
    m.put(tower([(2.06, 0.42, 0.34, 0.10, 0.10), (2.22, 0.62, 0.50, 0.14, 0.10), (2.58, 0.70, 0.56, 0.15, 0.10), (2.68, 0.58, 0.48, 0.12, 0.10)], 0, fs=[1, 0, 0]), "hips")
    m.prox((0, 0.10, 2.40), (0.68, 0.54, 0.28))
    m.put(S.slab([(-0.34, 0.34), (0.34, 0.34), (0.36, 0.06), (0.20, -0.42), (-0.20, -0.42), (-0.36, 0.06)], 0.10, 7, "xz", 0.025, (0, -0.52, 2.30)), "hips")
    m.put(plate(G.hazard(0.60, 0.17, 4, (0, 0.20), (4, 5), seed=5, wear=0.2) + [rect(-0.20, -0.30, 0.20, -0.255, 5), rect(-0.17, -0.20, 0.17, -0.155, 5)], (0, -0.575, 2.30), (1, 0, 0), (0, 0, 1)), "hips")
    m.put(disc((0.70, 0.10, 2.26), (1, 0, 0), 0.31, 0.30, 21, 10, 1, (0.13, 0.05, 7)), "hips", mir=True)
    # วงแหวนหมุนของปั้นจั่น = เอว
    m.put(S.lathe([(0.0, 2.68), (0.66, 2.68), (0.70, 2.72), (0.70, 2.80), (0.62, 2.84), (0.0, 2.84)], 21, 36, (0, 0.09, 0), notch=lambda t: 1 + 0.045 * math.cos(18 * t), angle=20, fslots=[1, 21, 20, 21, 1]), "hips")
    m.put(tower([(2.82, 0.54, 0.44, 0.13, 0.09), (3.02, 0.48, 0.38, 0.12, 0.09), (3.28, 0.70, 0.54, 0.14, 0.07)], 1), "spine")
    m.prox((0, 0.09, 3.0), (0.50, 0.40, 0.26))
    pw = lambda p: {"spine": 1 - smooth(2.95, 3.40, p[2]), "chest": smooth(2.95, 3.40, p[2])}
    for sx in (1, -1):
        for y0, y1 in ((-0.34, -0.50), (0.44, 0.60)):
            m.put([skin(c, pw) for c in piston((0.56 * sx, y0, 2.88), (0.82 * sx, y1, 3.46), 0.075)])
    # ตัวเรือน: อกกว้างคอดลงเอว
    m.put(tower([(3.22, 0.72, 0.56, 0.16, 0.06), (3.42, 0.94, 0.72, 0.20, 0.03), (3.96, 1.18, 0.85, 0.25, 0.0), (4.50, 1.26, 0.84, 0.25, 0.02), (4.80, 1.06, 0.66, 0.22, 0.06), (4.92, 0.74, 0.44, 0.16, 0.08)], 0,
                fs=[1, [0, 0, 1, 1, 1, 0, 0, 0], [0, 7, 1, 1, 1, 7, 0, 0], [7, 0, 0, 1, 0, 0, 7, 7], [0, 1, 1, 1, 1, 1, 0, 0]]), "chest")
    m.prox((0, 0.02, 4.0), (1.12, 0.78, 0.74))
    # แผ่นเกราะอกสองข้างเตา ตัดเฉียง + น็อต + ช่องระบายเรือง
    for sx in (1, -1):
        o = [(0.70, 3.44), (0.92, 3.52), (1.14, 4.02), (1.18, 4.46), (0.94, 4.72), (0.30, 4.72), (0.52, 4.44), (0.72, 4.20), (0.74, 3.74)]
        ch = S.slab([(x * sx, z - 4.1) for x, z in o], 0.11, 7, "xz", 0.030)
        R = S.rot_xyz((3, 0, 13 * sx))
        t = V3(0, -0.90, 4.1)
        ch.v[:, 0] -= 0.62 * sx
        m.put(ch.xform(R, tuple(t + (0.62 * sx, 0.02, 0))), "chest")
        n = R @ V3(0, -1, 0)
        q = lambda x, z, u=0.062: t + (0.62 * sx, 0.02, 0) + R @ V3(x * sx - 0.62 * sx, -u, z - 4.1)
        m.put(bolts([q(0.98, 3.74), q(1.05, 4.36), q(0.46, 4.63), q(0.88, 4.60)], n, 0.036), "chest")
        for i, z in enumerate((3.90, 4.02, 4.14)):
            a, b = q(0.86, z, 0.066), q(1.04 + 0.02 * i, z + 0.045, 0.066)
            m.put(S.quad(*[tuple(p) for p in ((a, q(1.04 + 0.02 * i, z, 0.066), b, q(0.86, z + 0.045, 0.066)) if sx > 0 else (q(1.04 + 0.02 * i, z, 0.066), a, q(0.86, z + 0.045, 0.066), b))], 24), "chest", lit=True)
    # คานไอพาดบ่า สีเหลืองซีด ปลายมีแถบเตือนกับไฟ
    sec = [(-0.20, 0), (0.20, 0), (0.20, 0.07), (0.05, 0.10), (0.05, 0.30), (0.20, 0.33), (0.20, 0.40), (-0.20, 0.40), (-0.20, 0.33), (-0.05, 0.30), (-0.05, 0.10), (-0.20, 0.07)]
    V, F = [], []
    for x in (-1.62, 1.62):
        V += [(x, 0.42 - a, 4.72 + b) for a, b in sec]
    F = [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)] + [(0, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1), tuple(range(12, 24))]
    ch = S.Chunk(V, F, 4, None, 20, fslot=[4, 4, 4, 22, 4, 4, 4, 4, 4, 22, 4, 4, 5, 5])
    if float((S._vnormals(ch.v, ch.f) * (ch.v - ch.v.mean(0))).sum()) < 0:
        ch.f = [f[::-1] for f in ch.f]
    m.put(ch, "chest")
    for x in (-1.0, -0.5, 0.5, 1.0):
        for y in (0.30, 0.54):
            m.put(S.bbox((x, y, 4.92), (0.022, 0.075, 0.11), 22), "chest")
    m.put(plate(G.hazard(0.62, 0.38, 3, (-1.28, 0), (5, 4), seed=3, wear=0.15) + G.hazard(0.62, 0.38, 3, (1.28, 0), (5, 4), seed=4, wear=0.25), (0, 0.42, 5.126), (1, 0, 0), (0, 1, 0)), "chest")


def furnace(m):
    # กรอบเตาแปดเหลี่ยม ผนังในอมแสง
    R = S.rot_xyz((0, 22.5, 0))
    fr = S.lathe([(0.70, -0.20), (0.70, 0.08), (0.62, 0.17), (0.52, 0.17), (0.48, 0.06), (0.47, -0.06)], 21, 8, axis=(0, -1, 0), angle=20, fslots=[1, 21, 21, 28, 27])
    m.put(fr.xform(R, tuple(FC)), "chest")
    a8 = [TAU * (i + 0.5) / 8 for i in range(8)]
    m.put(bolts([FC + (0.575 * math.cos(a), -0.172, 0.575 * math.sin(a)) for a in a8], (0, -1, 0), 0.040, 20), "chest")
    rg = np.random.default_rng(3)
    for k, (r, sl, dy) in enumerate(((0.465, 27, 0.014), (0.40, 25, 0.000), (0.31, 24, -0.014), (0.17, 26, -0.028))):
        pts = [(r * rg.uniform(0.86, 1.06) * math.cos(TAU * i / 11), r * rg.uniform(0.86, 1.06) * math.sin(TAU * i / 11)) for i in range(11)]
        m.put(plate([(pts, sl)], FC + (0, dy, 0), (1, 0, 0), (0, 0, 1)), "core" if k < 2 else "core2", lit=True)
    for x in (-0.24, 0.0, 0.24):
        h = 0.44 - 0.5 * abs(x) * 0.5
        m.put(beam(FC + (x, -0.085, -h), FC + (x, -0.085, h), 0.026, 0.026, 5, up=(0, 1, 0)), "chest")
    # บานเหล็กสองบาน มีช่องบานเกล็ดให้แสงลอด
    for sx, b in ((1, "door.L"), (-1, "door.R")):
        o = [(0.022, -0.47), (0.21, -0.47), (0.475, -0.20), (0.475, 0.20), (0.21, 0.47), (0.022, 0.47), (0.022, 0.20), (0.135, 0.145), (0.20, 0.0), (0.135, -0.145), (0.022, -0.20)]
        m.put(S.slab([(x * sx, z) for x, z in o], 0.075, 0, "xz", 0.022, tuple(FC + (0, -0.205, 0))), b)
        for z, x0, x1 in ((-0.345, 0.07, 0.26), (-0.175, 0.25, 0.41), (-0.025, 0.265, 0.42), (0.125, 0.25, 0.41), (0.295, 0.07, 0.26)):
            m.put(plate([rect(x0 * sx, z, x1 * sx, z + 0.048, 24)], FC + (0, -0.246, 0), (1, 0, 0), (0, 0, 1)), b, lit=True)
            m.put(S.bbox(tuple(FC + ((x0 + x1) / 2 * sx, -0.258, z + 0.066)), ((x1 - x0) / 2 + 0.012, 0.030, 0.014), 7), b)
        for z in (-0.17, 0.17):
            m.put(S.pipe([tuple(FC + (0.515 * sx, -0.20, z - 0.07)), tuple(FC + (0.515 * sx, -0.20, z + 0.07))], 0.040, 20, 6, 2), b)
    # ปากรางเทน้ำโลหะ ไหลย้อยลงท้อง
    m.put(S.slab([(-0.24, 0.10), (0.24, 0.10), (0.15, -0.14), (-0.15, -0.14)], 0.24, 21, "xz", 0.03, tuple(FC + (0, -0.06, -0.72))), "chest")
    drip = [(-0.125, 0.05), (0.125, 0.05), (0.120, -0.06), (0.095, -0.10), (0.085, -0.30), (0.055, -0.33), (0.045, -0.17), (0.015, -0.19), (0.005, -0.46), (-0.020, -0.50), (-0.045, -0.45), (-0.050, -0.20), (-0.085, -0.16), (-0.110, -0.24), (-0.122, -0.05)]
    m.put(plate([(drip, 24), ([(x * 0.55 - 0.004, z * 0.62 + 0.012) for x, z in drip], 26)], FC + (0, -0.190, -0.70), (1, 0, 0), (0, 0, 1)), "chest", lit=True)
    # รอยร้าวเรืองบนตัวเรือน
    m.put(plate(G.crack((-0.10, 0.12), (-0.34, -0.36), 0.050, 8, 5, 0.3, 24) + G.crack((0.12, 0.10), (0.30, -0.30), 0.042, 9, 5, 0.3, 24) + G.crack((0.0, 0.10), (0.03, -0.46), 0.060, 10, 6, 0.24, 24), (0, -0.768, 3.36), (1, 0, 0), (0, -0.62, 0.78), off=0.010), "chest", lit=True)


def backpack(m):
    # ตุ้มถ่วงคอนกรีต ผลึกแทงทะลุ
    h = (1.00, 0.34, 0.52)
    R, t = S.rot_xyz((-5, 0, 0)), V3(0, 1.02, 3.98)
    m.solid(G.block(h, 2, 31, 0.07, raw=6, taper=(0.90, 0.92), cuts=[((1, 0.4, 0.8), 1.05, 6), ((-0.8, 0.9, -0.7), 0.98, 6)]), h, R, t, "chest")
    tp = (0.90, 0.92)
    m.put(G.decal(G.hazard(1.70, 0.20, 6, (0, -0.34), (4, 5), seed=6, wear=0.35) + G.dots([(-0.62, 0.22), (0.62, 0.20), (0.0, 0.26)], 0.05, 5), "+y", h, tp).xform(R, t), "chest")
    k = [((0.10, 0.44), (-0.14, -0.20), 0.10, 13, 6), ((0.0, 0.16), (0.52, -0.04), 0.07, 14, 5), ((-0.04, 0.04), (-0.60, 0.16), 0.06, 15, 5)]
    m.put(G.decal(sum((G.crack(a, b, w, sd, n, 0.30, 24) for a, b, w, sd, n in k), []), "+y", h, tp, off=0.012).xform(R, t), "chest", lit=True)
    for i, (p, d, L, r) in enumerate((((0.24, 1.10, 4.42), (0.25, 0.75, 1.0), 0.95, 0.150), ((-0.10, 1.16, 4.40), (-0.35, 0.80, 0.9), 0.72, 0.120), ((0.52, 1.14, 4.36), (0.75, 0.70, 0.75), 0.64, 0.105),
                                      ((-0.46, 1.10, 4.40), (-0.70, 0.55, 0.9), 0.58, 0.095), ((0.06, 1.32, 4.10), (0.05, 1.0, 0.30), 0.52, 0.090))):
        m.put(G.crystal(p, d, L, r, 70 + i, 6 if r > 0.1 else 5), "chest", lit=True)
    # กว้านสลิงหลังคอ
    m.put(disc((0, 0.30, 5.18), (1, 0, 0), 0.22, 1.02, 3, 10, 3), "chest")
    for x in (-0.54, 0.54):
        m.put(disc((x, 0.30, 5.18), (1, 0, 0), 0.33, 0.07, 21, 12, 20), "chest")
    for i in range(7):
        x = -0.42 + 0.14 * i
        m.put(S.lathe([(0.225, -0.05), (0.262, 0.0), (0.225, 0.05)], 5 if i % 2 else 21, 10, (x, 0.30, 5.18), axis=(1, 0, 0), angle=50), "chest")
    # ปล่องไอเสียคู่ ปากเฉียงเรือง
    for x, y, z1 in ((-0.62, 0.86, 5.66), (-0.86, 0.74, 5.42)):
        m.put(S.pipe([(x, y, 4.36), (x, y, z1 - 0.28), (x - 0.03, y + 0.10, z1)], [0.095, 0.095, 0.105, 0.105, 0.125], 21, 8, 5, cap=False), "chest")
        m.put(S.lathe([(0.125, -0.06), (0.125, 0.06)], 3, 8, (x, y, 4.74), angle=30), "chest")
        a = V3(x - 0.03, y + 0.10, z1 - 0.045)
        m.put(plate([([(0.10 * math.cos(TAU * i / 8), 0.10 * math.sin(TAU * i / 8)) for i in range(8)], 24)], a, (1, 0, 0), (0, 0.94, -0.33)), "chest", lit=True)


def jib(m):
    """บูมโครงถักพาดหลัง ปลายมีรอกกับตะขอห้อย"""
    b0, d = V3(0.80, 0.70, 4.66), A_unit(JT - V3(0.80, 0.70, 4.66))
    u = A_unit(np.cross(d, (0, 0, 1.0)))
    v = np.cross(u, d)
    q = lambda c, w: [c - u * w - v * w, c + u * w - v * w, c + u * w + v * w, c - u * w + v * w]
    L = float(np.linalg.norm(JT - b0))
    m.put(truss(q(b0 + d * 0.10, 0.215), q(b0 + d * L * 0.94, 0.085), 5, 0.042, 4, 22), "jib")
    m.put(disc(b0, u, 0.21, 0.52, 21, 10, 1), "chest")
    m.put(disc(JT, u, 0.19, 0.10, 21, 12, 20, (0.07, 0.05, 4)), "jib")
    for s in (1, -1):
        m.put(beam(b0 + d * L * 0.88 + u * 0.085 * s, JT + u * 0.085 * s + d * 0.08, 0.055, 0.022, 4, up=v, caps=True), "jib")
    m.put(S.lathe([(0.0, 0.0), (0.075, 0.03), (0.075, 0.10), (0.0, 0.17)], 24, 6, tuple(JT + d * 0.17), axis=tuple(d)), "jib", lit=True)
    # สลิงยึดบูมกลับมาที่กว้าน
    for s in (1, -1):
        a, e = JT + u * 0.06 * s, V3(0.30 + 0.16 * s, 0.42, 5.26)
        ch = S.pipe([tuple(e), tuple((a + e) / 2 + (0, 0, -0.10)), tuple(a)], 0.022, 5, 4, 5)
        k = lambda p, a=a, e=e: float(np.clip((p - e) @ (a - e) / ((a - e) @ (a - e)), 0, 1))
        m.put(skin(ch, lambda p: {"chest": 1 - k(p), "jib": k(p)}))
    e = JT + (0.02, 0.08, -1.10)
    m.put(rope([tuple(JT + (0, 0.02, -0.12)), tuple(JT + (0.02, 0.06, -0.60)), tuple(e)], 0.030, ["hk1", "hk1", "hk2"], 6, seg=4))
    m.put(S.bbox(tuple(e + (0, 0, -0.05)), (0.085, 0.075, 0.13), 4, 0.022), "hk2")
    m.put(disc(e + (0, 0, -0.02), (0, 1, 0), 0.10, 0.19, 21, 8), "hk2")
    m.put(hook(e + (0, 0, -0.12), 0.52, 20), "hk2")


# ================================================================ หัว
def head(m):
    """ห้องคนขับเป็นกะโหลกยักษ์: หน้าลาด คิ้วคานเหล็กขมวด ตาโคมไฟโปน จมูกราง ฟันแผ่นเข็มพืด เขี้ยวโง้งขึ้น รอกคู่เป็นสันผม"""
    b = "head"
    m.put(tower([(4.98, 0.30, 0.30, 0.08, -0.74), (5.14, 0.41, 0.42, 0.11, -0.76), (5.46, 0.48, 0.47, 0.13, -0.76), (5.64, 0.42, 0.40, 0.13, -0.70), (5.74, 0.24, 0.26, 0.08, -0.64)], 0, fs=[1, 0, [0, 0, 0, 1, 0, 0, 0, 0], 0]), b)
    m.prox((0, -0.74, 5.36), (0.44, 0.42, 0.34))
    m.put(S.slab([(-0.40, 5.14), (0.40, 5.14), (0.47, 5.36), (0.40, 5.50), (-0.40, 5.50), (-0.47, 5.36)], 0.08, 5, "xz", 0.02, (0, -1.21, 0)), b)
    for sx in (1, -1):
        c = V3(0.215 * sx, -1.25, 5.315)
        m.put(S.lathe([(0.158, -0.03), (0.158, 0.070), (0.136, 0.098), (0.122, 0.098), (0.114, 0.045)], 21, 12, tuple(c), axis=(0.10 * sx, -1, -0.04), angle=30, fslots=[21, 20, 20, 28]), b)
        ax = A_unit(V3(0.10 * sx, -1, -0.04))
        uu = A_unit(np.cross((0, 0, 1.0), -ax))
        vv = np.cross(-ax, uu) * -1
        ng = lambda r, n, k: [(r * math.cos(TAU * i / n + k), r * math.sin(TAU * i / n + k)) for i in range(n)]
        for r, sl, o in ((0.124, 24, 0.055), (0.048, 26, 0.070)):
            ch = plate([(ng(r, 10, 0.1), sl)], c + ax * o, uu, (0, 0, 1))
            if S._vnormals(ch.v, ch.f)[0] @ ax < 0:
                ch.f = [f[::-1] for f in ch.f]
            m.put(ch, "eyes", lit=True)
        # คิ้วคานเหล็กเฉียงลงกลางหน้า
        m.put(S.slab([(0.012 * sx, 5.245), (0.10 * sx, 5.270), (0.50 * sx, 5.455), (0.60 * sx, 5.680), (0.30 * sx, 5.560), (0.012 * sx, 5.440)], 0.22, 4, "xz", 0.035, (0, -1.285, 0), edge=22), b)
        m.put(S.slab([(0.06 * sx, 5.140), (0.40 * sx, 5.150), (0.44 * sx, 5.300), (0.30 * sx, 5.242), (0.07 * sx, 5.215)], 0.17, 7, "xz", 0.02, (0, -1.265, 0)), b)
        # แก้มข้าง + สลักบานพับกราม
        m.put(S.slab([(-1.20, 5.16), (-0.94, 5.00), (-0.56, 5.04), (-0.40, 5.38), (-0.52, 5.60), (-1.02, 5.62)], 0.09, 7, "yz", 0.025, (0.50 * sx, 0, 0)), b)
        m.put(disc((0.55 * sx, -0.68, 5.14), (1, 0, 0), 0.115, 0.10, 21, 8, 20), b)
        m.put(plate([rect(-0.15, 0, 0.15, 0.032, 24), rect(-0.12, 0.075, 0.12, 0.107, 24)], (0.549 * sx, -0.78, 5.38), (0, 1 * sx, 0), (0, 0, 1)), b, lit=True)
        # สลิงข้างขมับโค้งลงบ่า
        for j, (z0, y1, x1) in enumerate(((5.44, -0.62, 1.00), (5.26, -0.74, 0.86))):
            pts = [(0.46 * sx, -0.62 + 0.10 * j, z0), (0.74 * sx, -0.74, z0 - 0.10), (0.90 * sx, -0.86, 4.98 - 0.10 * j), (x1 * sx, y1, 4.70)]
            m.put(rope(pts, 0.046, ["head", "head", "chest", "chest"], 7))
    m.put(S.bbox((0, -1.27, 5.235), (0.050, 0.075, 0.115), 21, 0.018, taper=0.7), b)
    # ฟันบน/ฟันล่างหยักสลับ เรืองลอดซอกฟัน
    m.put(plate([rect(-0.30, 0, 0.30, 0.13, 27)], (0, -1.105, 4.99), (1, 0, 0), (0, 0, 1)), b, lit=True)
    tooth = lambda x, z, y, h, w, s: S.Chunk([(x - w, y, z), (x + w, y, z), (x + w * 0.55, y - 0.01, z + h), (x - w * 0.55, y - 0.01, z + h), (x - w, y + 0.10, z), (x + w, y + 0.10, z)],
                                            [(0, 1, 2, 3), (4, 0, 3), (1, 5, 2), (5, 4, 3, 2)] if h > 0 else [(3, 2, 1, 0), (3, 0, 4), (2, 5, 1), (2, 3, 4, 5)], s, None, 20)
    for x in (-0.24, -0.12, 0.0, 0.12, 0.24):
        m.put(tooth(x, 5.13, -1.17, -0.105, 0.050, 23), b)
    m.put(tower([(4.72, 0.20, 0.14, 0.05, -0.96), (4.82, 0.34, 0.25, 0.08, -0.93), (4.96, 0.40, 0.30, 0.09, -0.92)], 1, fs=[0, 7]), "jaw")
    m.put(S.slab([(-0.22, 0.06), (0.22, 0.06), (0.14, -0.13), (-0.14, -0.13)], 0.08, 4, "xz", 0.02, (0, -1.21, 4.85), edge=22), "jaw")
    for x in (-0.18, -0.06, 0.06, 0.18):
        m.put(tooth(x, 4.95, -1.20, 0.100, 0.046, 23), "jaw")
    for sx in (1, -1):
        m.put(tuft((0.315 * sx, -1.13, 4.90), (0.34 * sx, -0.55, 0.62), 0.56, 0.088, (-0.12 * sx, 0.05, 0.40), 20, 23, up=(sx, 0.2, 0.0), n=3, flat=0.8), "jaw")
    # รอกคู่บนกระหม่อม + แผงยึด
    for x in (-0.13, 0.13):
        m.put(S.lathe([(0.0, -0.065), (0.36, -0.065), (0.300, 0.0), (0.36, 0.065), (0.0, 0.065)], 21, 14, (x, -0.52, 5.90), axis=(1, 0, 0), angle=30, fslots=[21, 5, 5, 21]), b)
    for x in (-0.235, 0.235):
        m.put(S.slab([(-0.96, 5.60), (-0.12, 5.60), (-0.34, 6.02), (-0.68, 6.04)], 0.045, 4 if x else 1, "yz", 0.0, (x, 0, 0)), b)
    m.put(disc((0, -0.52, 5.90), (1, 0, 0), 0.080, 0.62, 20, 8), b)
    for x in (-0.13, 0.13):
        m.put(rope([(x, -1.17, 5.58), (x, -1.00, 5.88), (x, -0.80, 6.14), (x, -0.52, 6.245), (x, -0.24, 6.16), (x * 1.6, 0.06, 5.86)], 0.056, None, 9), b)


def hair(m):
    """สลิงทั้งม้วนเป็นแผงผมคลุมหลัง ปลายมีตะขอ ห่วง และผลึก"""
    ends = {"ha": 2, "hb": 0, "hc": 1, "hd": 2, "he": 0}
    for k, P in HAIR.items():
        P = [V3(*p) for p in P]
        bs = ["head", k + "1", k + "1", k + "2", k + "2", k + "3", k + "3"]
        side = 1 if P[0][0] >= 0 else -1
        root = [V3(P[0][0] * 0.62, -0.50, 5.74), V3(P[0][0] * 0.95, -0.20, 5.84)]
        for j, (dx, dz, r) in enumerate(((0.0, 0.0, 0.080), (0.15, 0.42, 0.064))):
            q = [p + (dx * side * (0.4 + 0.3 * i), 0.03 * j, dz * (i / 3)) for i, p in enumerate(P)]
            m.put(rope([tuple(p) for p in root + q], r, bs, 11, slots=((21, 5), (7, 1))[j]))
            e = q[-1]
            if j == 0:
                t = ends[k]
                m.put(S.lathe([(0.075, -0.09), (0.090, 0.0), (0.075, 0.09)], 4, 7, tuple(e + (0, 0, 0.02)), angle=30), k + "3")
                if t == 0:
                    m.put(hook(e, 0.42, 20, yaw=35 * side), k + "3")
                elif t == 1:
                    m.put(G.crystal(e + (0, 0, -0.02), (0.05, 0.08, -1), 0.50, 0.095, 90, 6), k + "3", lit=True)
                else:
                    m.put(S.pipe([tuple(e + (0.10 * math.sin(a), 0, -0.13 + 0.12 * math.cos(a))) for a in np.linspace(0, TAU, 8)], 0.026, 20, 5, 8, cap=False), k + "3")
                    m.put(S.bbox(tuple(e + (0, 0, -0.38)), (0.085, 0.085, 0.15), 21, 0.03, taper=0.7), k + "3")


# ================================================================ แขนขวา: โครงตอกเข็ม
def corrugated(a0, a1, b0, b1, ribs, amp, slot, edge):
    """แผ่นเข็มพืดลอนคางหมูระหว่างขอบบน a0-a1 กับขอบล่าง b0-b1"""
    a0, a1, b0, b1 = (np.asarray(p, float) for p in (a0, a1, b0, b1))
    n = A_unit(np.cross(b0 - a0, a1 - a0))
    n = -n if n[0] > 0 else n
    st = []
    for i in range(ribs):
        for f, h in ((0.0, 0), (0.22, 0), (0.36, 1), (0.78, 1), (0.92, 0)):
            st.append(((i + f) / ribs, h))
    st.append((1.0, 0))
    V = []
    for sk in (0.0, -0.035):
        for t, h in st:
            for p, q in ((a0, a1), (b0, b1)):
                V.append(p + (q - p) * t + n * (h * amp + sk))
    k = len(st)
    F, fs = [], []
    for i in range(k - 1):
        a, b, c, d = 2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1
        F += [(a, b, c, d), (d + 2 * k, c + 2 * k, b + 2 * k, a + 2 * k), (a, a + 2 * k, b + 2 * k, b), (c, c + 2 * k, d + 2 * k, d)]
        fs += [slot, 1, edge, edge]
    F += [(0, 1, 1 + 2 * k, 2 * k), (2 * k - 2, 4 * k - 2, 4 * k - 1, 2 * k - 1)]
    fs += [edge, edge]
    ch = S.Chunk(V, F, slot, None, 20, fslot=fs)
    if float(np.cross(ch.v[F[0][1]] - ch.v[F[0][0]], ch.v[F[0][2]] - ch.v[F[0][0]]) @ n) < 0:
        ch.f = [f[::-1] for f in ch.f]
    return ch


def right_arm(m):
    # เกราะไหล่แผ่นเข็มพืดสามชั้น
    for (xa, za), (xb, zb), y0, y1, sl in (((-1.96, 4.52), (-2.16, 3.96), -0.60, 0.62, 3), ((-1.74, 4.86), (-2.06, 4.36), -0.68, 0.70, 0), ((-1.02, 5.06), (-1.92, 4.80), -0.74, 0.66, 3)):
        m.put(corrugated((xa, y1, za), (xa, y0, za), (xb, y1, zb), (xb, y0, zb), 3, 0.085, sl, 7), "paul.R")
    m.prox((-1.62, 0.05, 4.52), (0.40, 0.55, 0.36))
    # ต้นแขน: คานกล่องเจาะรูลดน้ำหนัก + ไฮดรอลิก
    u, x = "upperarm.R", -1.67
    m.put(disc((-1.62, 0.05, 4.40), (1, 0, 0), 0.40, 0.66, 1, 10, 21), "shoulder.R")
    m.put(tower([(3.12, 0.20, 0.24, 0.05, 0.09, -1.71), (3.32, 0.28, 0.33, 0.08, 0.08, -1.70), (4.22, 0.30, 0.36, 0.09, 0.05, -1.64), (4.46, 0.20, 0.26, 0.06, 0.05, -1.62)], 0, fs=[1, 0, 1]), u)
    m.prox((x, 0.07, 3.80), (0.27, 0.32, 0.58))
    for s in (1, -1):
        m.put(plate(G.dots([(0.0, 0.30), (0.0, -0.04), (0.0, -0.34)], 0.115, 5, 8), (x + 0.297 * s, 0.07, 3.80), (0, s, 0), (0.03, 0, 1), off=0.012), u)
    m.put(piston((-1.66, -0.40, 4.24), (-1.74, -0.36, 2.86), 0.095), u)
    # ศอก + ปลายแขน
    m.put(disc((-1.72, 0.10, 3.08), (1, 0, 0), 0.30, 0.74, 21, 10, 1, (0.14, 0.06, 4)), "forearm.R")
    f = "forearm.R"
    m.put(tower([(1.70, 0.20, 0.24, 0.06, 0.0, -1.74), (1.92, 0.28, 0.32, 0.08, 0.01, -1.74), (2.62, 0.33, 0.36, 0.10, 0.05, -1.73), (2.90, 0.24, 0.28, 0.07, 0.08, -1.72)], 7, fs=[1, 0, 7]), f)
    m.prox((-1.73, 0.03, 2.30), (0.30, 0.34, 0.50))
    m.put(plate(G.hazard(0.46, 0.20, 3, (0, 0), (4, 5), seed=11, wear=0.2), (-1.74, -0.326, 2.16), (1, 0, 0), (0, 0.06, 1), off=0.022), f)
    m.put(rope([(-1.50, 0.42, 3.30), (-1.42, 0.62, 2.80), (-1.56, 0.50, 2.20), (-1.72, 0.30, 1.90)], 0.042, ["upperarm.R", "forearm.R", "forearm.R"], 7))
    rig_arm(m)


def rig_arm(m):
    """โครงตอก: เสานำสี่ขา รอกยอด ลูกตุ้ม เข็มคอนกรีตปลายสว่าน ปากคีบเข็ม"""
    h, x = "hand.R", MX
    zt, zb = WZ + 2.45, WZ - 1.52
    m.put(disc((-1.86, 0.0, WZ), (1, 0, 0), 0.29, 0.62, 21, 10, 1, (0.13, 0.05, 4)), h)
    q = lambda z, w=0.205, d=0.165: [(x - w, 0.01 - d, z), (x + w, 0.01 - d, z), (x + w, 0.01 + d, z), (x - w, 0.01 + d, z)]
    m.put(truss(q(zb), q(zt), 7, 0.050, 0, 3, sides=(1, 2, 3)), h)
    m.prox((x, 0.02, (zt + zb) / 2), (0.22, 0.17, (zt - zb) / 2))
    m.put(S.bbox((x, 0.02, WZ), (0.27, 0.235, 0.36), 7, 0.05), h)                                    # ปลอกยึดกลางเสา
    for s in (1, -1):                                                                                # รางขัดเงาให้ลูกตุ้มวิ่ง
        m.put(beam((x + 0.205 * s, -0.215, zb + 0.10), (x + 0.205 * s, -0.215, zt), 0.036, 0.030, 20, up=(0, 1, 0), caps=True), h)
    # รอกยอดเสา
    m.put(tower([(zt - 0.06, 0.29, 0.26, 0.05, -0.06, x), (zt + 0.10, 0.31, 0.34, 0.06, -0.14, x), (zt + 0.22, 0.22, 0.26, 0.05, -0.14, x)], 4, fs=[4, 22]), h)
    for y in (-0.40, 0.16):
        m.put(disc((x, y, zt + 0.26), (1, 0, 0), 0.205, 0.13, 21, 12, 20, (0.07, 0.05, 4)), h)
    m.put(rope([(x, RY - 0.02, zt + 0.10), (x, RY - 0.02, WZ + 0.60)], 0.030, None, 3, seg=4), h)
    m.put(rope([(x, 0.36, zt + 0.28), (x, 0.34, WZ + 0.9), (x + 0.10, 0.30, WZ + 0.10)], 0.030, None, 4, seg=4), h)
    # ปากคีบเข็มที่โคนเสา
    zc = zb + 0.20
    for sx in (1, -1):
        m.put(S.bbox((x + 0.300 * sx, RY + 0.03, zc), (0.060, 0.34, 0.15), 4, 0.025), h)
        m.put(plate(G.hazard(0.60, 0.26, 3, (0, 0), (5, 4), seed=12, wear=0.1), (x + 0.361 * sx, RY + 0.03, zc), (0, sx, 0), (0, 0, 1), off=0.003), h)
    m.put(S.bbox((x, RY - 0.29, zc), (0.30, 0.055, 0.12), 21, 0.02), h)
    m.put(S.bbox((x, RY + 0.29, zc), (0.26, 0.05, 0.14), 1), h)
    # ---- ลูกตุ้ม
    r = "prop.ram"
    z0 = WZ - 0.52
    m.put(tower([(z0, 0.25, 0.21, 0.06, RY, x), (z0 + 0.10, 0.36, 0.30, 0.08, RY, x), (z0 + 0.40, 0.36, 0.30, 0.08, RY, x), (z0 + 0.44, 0.32, 0.265, 0.07, RY, x), (z0 + 0.98, 0.32, 0.265, 0.07, RY, x), (z0 + 1.02, 0.36, 0.30, 0.08, RY, x), (z0 + 1.20, 0.34, 0.28, 0.08, RY, x), (z0 + 1.32, 0.18, 0.15, 0.05, RY, x)], 0,
                fs=[21, 7, 1, 0, 1, 7, 21]), r)
    m.prox((x, RY, z0 + 0.66), (0.34, 0.28, 0.62))
    m.put(plate(G.hazard(0.55, 0.27, 3, (0, 0), (4, 5), seed=13, wear=0.12), (x, RY - 0.303, z0 + 0.25), (1, 0, 0), (0, 0, 1)), r)
    for s in (1, -1):
        m.put(plate(G.hazard(0.43, 0.27, 3, (0, 0), (4, 5), seed=14, wear=0.2), (x + 0.363 * s, RY, z0 + 0.25), (0, s, 0), (0, 0, 1)), r)
        m.put(plate([rect(-0.15, -0.16 + 0.12 * i, 0.15, -0.105 + 0.12 * i, 24) for i in range(3)], (x + 0.323 * s, RY, z0 + 0.71), (0, s, 0), (0, 0, 1)), r, lit=True)
        m.put(S.bbox((x + 0.205 * s, RY + 0.27, z0 + 0.25), (0.055, 0.060, 0.10), 21), r)
        m.put(S.bbox((x + 0.205 * s, RY + 0.27, z0 + 1.10), (0.055, 0.060, 0.08), 21), r)
    m.put(plate([([(-0.16, 0.16), (0, -0.02), (0.16, 0.16), (0.16, 0.06), (0, -0.12), (-0.16, 0.06)], 24), ([(-0.16, 0.02), (0, -0.16), (0.16, 0.02), (0.16, -0.08), (0, -0.26), (-0.16, -0.08)], 24)], (x, RY - 0.268, z0 + 0.76), (1, 0, 0), (0, 0, 1)), r, lit=True)   # ลูกศรคู่ชี้ลง
    # ---- เข็ม + ปลายสว่าน
    p = "prop.pile"
    zh, zs = WZ - 0.54, WZ - 1.86
    m.put(S.bbox((x, RY, zh - 0.06), (0.245, 0.225, 0.065), 21, 0.025), p)
    m.put(S.bbox((x, RY, (zh + zs) / 2 - 0.02), (0.185, 0.185, (zh - zs) / 2), 2, 0.045), p)
    m.put(S.lathe([(0.200, zs - 0.12), (0.215, zs - 0.05), (0.215, zs + 0.10), (0.195, zs + 0.14)], 21, 8, (x, RY, 0), angle=30), p)
    m.put(S.lathe([(0.221, zs - 0.015), (0.221, zs + 0.035)], 24, 8, (x, RY, 0), angle=30), p, lit=True)
    zt2 = zs - 0.90
    m.put(S.lathe([(0.0, zt2), (0.045, zt2 + 0.16), (0.110, zs - 0.10)], 21, 7, (x, RY, 0), angle=40), p)
    V, F, fs = [], [], []
    N = 22
    for i in range(N + 1):
        t = i / N
        a = TAU * 2.1 * t
        R = 0.315 * (1 - 0.80 * smooth(0.45, 1.05, t)) * smooth(-0.12, 0.10, t)
        z = zs - 0.10 - (zs - 0.10 - zt2 - 0.05) * t
        c, s = math.cos(a), math.sin(a)
        for rr, dz in ((0.03, 0.030), (R * 0.84, 0.022), (R, 0.0), (R * 0.84, -0.022), (0.03, -0.030)):
            V.append((x + c * rr, RY + s * rr, z + dz))
    for i in range(N):
        for j in range(4):
            a = i * 5 + j
            F.append((a, a + 1, a + 6, a + 5))
            fs.append((20, 24, 24, 21)[j])
    ch = S.Chunk(V, F, 20, None, 35, fslot=fs)
    f0 = F[4 * 8]
    if np.cross(ch.v[f0[1]] - ch.v[f0[0]], ch.v[f0[2]] - ch.v[f0[0]])[2] < 0:
        ch.f = [f[::-1] for f in ch.f]
    m.put(ch, p)


# ================================================================ แขนซ้าย: บูมรถขุด + บุ้งกี๋
def left_arm(m):
    # ไหล่: ก้อนหัวเข็มแตก เหล็กโผล่ ผลึกแทง
    h, R, t = (0.60, 0.62, 0.36), S.rot_xyz((0, -12, 4)), V3(1.66, 0.06, 4.86)
    m.solid(G.block(h, 2, 41, 0.075, raw=6, taper=(0.82, 0.88), cuts=[((1, -0.5, 0.9), 0.66, 6), ((0.6, 1, 0.6), 0.70, 6)]), h, R, t, "paul.L")
    m.put(G.decal(G.hazard(0.95, 0.24, 4, (0, -0.10), (4, 5), seed=7, wear=0.3), "-y", h, (0.82, 0.88)).xform(R, t), "paul.L")
    m.put(G.decal(G.hazard(0.95, 0.24, 4, (0, -0.10), (4, 5), seed=8, wear=0.35), "+x", h, (0.82, 0.88)).xform(R, t), "paul.L")
    m.put(G.decal(G.crack((-0.44, 0.28), (0.20, 0.10), 0.06, 24, 5, 0.3, 24) + G.crack((0.0, 0.2), (0.12, -0.42), 0.05, 25, 5, 0.3, 24), "+z", h, (0.82, 0.88), off=0.012).xform(R, t), "paul.L", lit=True)
    for y, z, b in ((-0.30, 5.02, 0.10), (-0.05, 5.08, -0.06), (0.26, 5.00, 0.12)):
        m.put(G.rebar([(2.02, y, z - 0.10), (2.34, y + b * 0.5, z - 0.02), (2.46, y + b, z + 0.20)], 0.030, 3, 5), "paul.L")
    for i, (p, d, L, r) in enumerate((((1.62, 0.34, 5.14), (0.25, 0.45, 1.0), 0.70, 0.125), ((1.88, 0.40, 5.02), (0.85, 0.55, 0.85), 0.52, 0.095), ((1.40, 0.44, 5.14), (-0.30, 0.70, 0.9), 0.46, 0.085))):
        m.put(G.crystal(p, d, L, r, 80 + i, 6 if r > 0.1 else 5), "paul.L", lit=True)
    # บูมคอห่าน
    u = "upperarm.L"
    m.put(disc((1.62, 0.05, 4.40), (1, 0, 0), 0.36, 0.62, 1, 10, 21), "shoulder.L")
    o = [(-0.24, 4.58), (0.22, 4.62), (0.44, 4.26), (0.56, 3.76), (0.40, 3.24), (0.30, 2.92), (-0.08, 2.88), (-0.14, 3.26), (0.08, 3.72), (-0.10, 4.14)]
    m.put(S.slab(o, 0.46, 4, "yz", 0.045, (1.67, 0, 0), edge=22), u)
    m.prox((1.67, 0.15, 3.75), (0.22, 0.28, 0.70))
    for s in (1, -1):
        m.put(plate([([(-0.02, 0.62), (0.16, 0.62), (0.32, 0.20), (0.40, -0.06), (0.26, -0.44), (0.12, -0.40), (0.22, -0.06), (0.06, 0.34)] if s > 0 else [(-x, z) for x, z in [(-0.02, 0.62), (0.16, 0.62), (0.32, 0.20), (0.40, -0.06), (0.26, -0.44), (0.12, -0.40), (0.22, -0.06), (0.06, 0.34)]], 22)], (1.67 + 0.232 * s, 0, 3.75), (0, s, 0), (0, 0, 1)), u)
        m.put(bolts([(1.67 + 0.232 * s, 0.34, 4.28), (1.67 + 0.232 * s, 0.10, 3.10)], (s, 0, 0), 0.050), u)
    for dx in (-0.13, 0.13):
        m.put(piston((1.65 + dx, -0.34, 4.26), (1.72 + dx, -0.32, 2.96), 0.075), u)
    # แขนงัด
    f = "forearm.L"
    m.put(disc((1.72, 0.10, 3.08), (1, 0, 0), 0.27, 0.66, 21, 10, 1, (0.13, 0.06, 7)), f)
    m.put(tower([(1.74, 0.15, 0.17, 0.04, 0.0, 1.74), (1.96, 0.19, 0.23, 0.05, 0.02, 1.74), (2.70, 0.24, 0.36, 0.07, 0.10, 1.73), (3.02, 0.21, 0.28, 0.06, 0.12, 1.72), (3.30, 0.17, 0.16, 0.05, 0.26, 1.72)], 0, fs=[1, 0, 0, 7]), f)
    m.prox((1.73, 0.08, 2.40), (0.21, 0.28, 0.58))
    m.put(piston((1.72, 0.46, 3.20), (1.74, 0.36, 1.96), 0.085), f)
    m.put(plate(G.hazard(0.34, 0.18, 2, (0, 0), (4, 5), seed=15, wear=0.1), (1.74, -0.235, 2.10), (1, 0, 0), (0, -0.10, 1), off=0.012), f)
    bucket(m)


def bucket(m):
    """บุ้งกี๋: เปลือกโค้งหน้าตัดเสี้ยวจันทร์ ปากหันเข้าหาตัว เขี้ยวห้าซี่ปลายเหล็กขาว"""
    h, c = "hand.L", V3(1.74, 0.0, WZ)
    prof = [(-0.12, 0.06), (0.16, 0.12), (0.40, -0.08), (0.52, -0.42), (0.50, -0.78), (0.32, -1.08), (0.02, -1.24), (-0.22, -1.27)]
    inn = [(-0.12, -0.02), (0.13, 0.03), (0.33, -0.13), (0.44, -0.43), (0.42, -0.74), (0.27, -1.00), (0.0, -1.15), (-0.22, -1.20)]
    n, Y = len(prof), 0.66
    V = [(c[0] + x, y, c[2] + z) for y in (-Y, Y) for x, z in prof] + [(c[0] + x, y, c[2] + z) for y in (-Y + 0.05, Y - 0.05) for x, z in inn]
    F, fs = [], []
    for i in range(n - 1):
        F.append((i, i + 1, n + i + 1, n + i))
        fs.append(7 if i % 2 else 0)
        F.append((2 * n + i + 1, 2 * n + i, 3 * n + i, 3 * n + i + 1))
        fs.append(5 if i < 5 else 1)
    F += [(n - 1, 2 * n + n - 1, 3 * n + n - 1, n + n - 1), (0, n, 3 * n, 2 * n)]
    fs += [20, 21]
    ch = S.Chunk(V, F, 0, None, 30, fslot=fs)
    f0 = F[0]
    a = np.cross(ch.v[f0[1]] - ch.v[f0[0]], ch.v[f0[2]] - ch.v[f0[0]])
    if a[2] < 0:
        ch.f = [f[::-1] for f in ch.f]
    m.put(ch, h)
    for s in (1, -1):                                     # แผ่นข้าง ขอบปากหนาขึ้นเป็นใบตัด
        o = [(-0.34, -0.10)] + [(x * 1.03, z * 1.02) for x, z in prof[1:]] + [(-0.40, -0.70)]
        m.put(S.slab(o, 0.085, 4, "xz", 0.022, tuple(c + (0, (Y + 0.02) * s, 0)), edge=22), h)
        m.put(plate(G.hazard(0.50, 0.24, 3, (0.10, -0.62), (5, 4), seed=16 + s, wear=0.1), c + (0, (Y + 0.064) * s, 0), (-s, 0, 0), (0, 0, 1)) if s > 0 else plate(G.hazard(0.50, 0.24, 3, (0.10, -0.62), (5, 4), seed=15, wear=0.1), c + (0, (Y + 0.064) * s, 0), (1, 0, 0), (0, 0, 1)), h)
        m.put(S.slab([(-0.46, -0.16), (-0.32, -0.10), (-0.36, -0.72), (-0.52, -0.78)], 0.055, 23, "xz", 0.018, tuple(c + (0, (Y + 0.02) * s, 0))), h)
    for i in range(5):                                    # เขี้ยว
        y = -0.52 + 0.26 * i
        L = 0.40 + 0.06 * (i in (0, 4))
        d = A_unit(V3(-1, 0, -0.42))
        b = c + (-0.20, y, -1.235)
        up = A_unit(np.cross((0, 1.0, 0), d))
        for t0, t1, w0, w1, h0, h1, sl in ((-0.04, 0.17, 0.085, 0.075, 0.062, 0.055, 1), (0.13, L, 0.066, 0.022, 0.050, 0.008, 23)):
            P0, P1 = b + d * t0, b + d * t1
            V = [P0 + (0, a * w0, 0) + up * e * h0 for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [P1 + (0, a * w1, 0) + up * e * h1 for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            m.put(S._orient(S.Chunk(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)], sl, None, 20)), h)
    for s in (1, -1):                                     # หูยึดกับแขนงัด
        m.put(S.slab([(-0.22, 0.02), (0.26, 0.02), (0.20, 0.30), (0.04, 0.40), (-0.14, 0.30)], 0.07, 21, "xz", 0.0, tuple(c + (0.0, 0.225 * s, 0.0))), h)
    m.put(disc(c + (0.02, 0, 0.18), (0, 1, 0), 0.10, 0.62, 20, 8), h)
    for i, (y, z, d, L, r) in enumerate(((-0.24, -0.72, (-1, -0.25, 0.30), 0.46, 0.105), (0.10, -0.84, (-1, 0.10, 0.15), 0.54, 0.125), (0.36, -0.62, (-1, 0.35, 0.40), 0.40, 0.090))):
        m.put(G.crystal(c + (0.36, y, z), d, L, r, 100 + i, 5), h, lit=True)
    m.prox(tuple(c + (0.12, 0, -0.60)), (0.36, 0.62, 0.62))


# ================================================================ ขา: มัดเสาเข็ม หน้าแข้งกล่องเหล็ก ตีนตะขาบ
def legs(m):
    R, h = G.frame(BONES, "thigh.L")
    m.put(disc((0.64, 0.10, 2.24), (1, 0, 0), 0.24, 0.30, 21, 10, 1), "thigh.L", mir=True)
    for i, (x, y, z0, z1) in enumerate(((-0.165, 0.15, 0.02, 0.82), (0.175, 0.14, -0.10, 0.80), (0.01, -0.165, -0.04, 0.86))):
        L = (z1 - z0) / 2
        m.put(S.bbox((x, y, (z0 + z1) / 2), (0.155, 0.150, L), 2 if i != 1 else 6, 0.030).xform(R, h), "thigh.L", mir=True)
    for z in (0.20, 0.58):
        m.put(tower([(z, 0.36, 0.34, 0.15), (z + 0.10, 0.36, 0.34, 0.15)], 21, caps=(False, False)).xform(R, h), "thigh.L", mir=True)
    m.prox(tuple(h + R @ V3(0, 0, 0.42)), (0.32, 0.32, 0.42), mir=True)
    # เข่า + แผ่นครอบแถบเตือน
    m.put(disc((0.80, -0.06, 1.40), (1, 0, 0), 0.27, 0.70, 21, 10, 1, (0.12, 0.05, 7)), "shin.L", mir=True)
    m.put(S.slab([(-0.25, 0.26), (0.25, 0.26), (0.33, 0.02), (0.20, -0.36), (-0.20, -0.36), (-0.33, 0.02)], 0.12, 4, "xz", 0.035, edge=22).xform(S.rot_xyz((-8, 0, 0)), (0.81, -0.42, 1.36)), "shin.L", mir=True)
    m.put(plate(G.hazard(0.46, 0.20, 3, (0, 0.06), (5, 4), seed=18, wear=0.15), (0.81, -0.485, 1.355), (1, 0, 0), (0, 0.14, 1), off=0.004), "shin.L", mir=True)
    m.put(tower([(0.58, 0.32, 0.34, 0.09, 0.10, 0.84), (0.72, 0.42, 0.42, 0.12, 0.09, 0.84), (1.06, 0.36, 0.36, 0.10, 0.02, 0.83), (1.30, 0.24, 0.26, 0.07, -0.03, 0.81)], 0, fs=[1, 0, 7]), "shin.L", mir=True)
    m.prox((0.83, 0.05, 0.92), (0.36, 0.36, 0.34), mir=True)
    m.put(plate([rect(-0.13, -0.10 + 0.085 * i, 0.13, -0.062 + 0.085 * i, 24) for i in range(3)], (0.84, -0.335, 0.86), (1, 0, 0), (0, 0.18, 1), off=0.018), "shin.L", mir=True, lit=True)
    # ตีนตะขาบ
    f, cx, cy, cz = "foot.L", 0.84, -0.18, 0.345
    a, r = 0.76, 0.32
    o = [(cy - a - r * math.sin(t), cz + r * math.cos(t)) for t in np.linspace(0, math.pi, 6)] + [(cy + a * 0.92 + r * 0.92 * math.sin(t), cz - 0.02 - r * 0.92 * math.cos(t)) for t in np.linspace(0, math.pi, 6)]
    m.put(S.slab(o, 0.60, 5, "yz", 0.0, (cx, 0, 0)), f, mir=True)
    P = np.array(o + [o[0]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    N = 17
    for i in range(N):                                    # ดอกตีนตะขาบ
        q = L[-1] * (i + 0.5) / N
        k = int(np.searchsorted(L, q)) - 1
        e = A_unit(P[k + 1] - P[k])
        p = P[k] + e * (q - L[k])
        nn = V3(0, e[1], -e[0]) * (1 if (e[1] * (p[0] - cy) - e[0] * (p[1] - cz)) > 0 else -1)
        t = V3(0, e[0], e[1])
        c0 = V3(cx, p[0], p[1])
        V = [c0 + (sx * 0.37, 0, 0) + t * w + nn * hh for sx in (-1, 1) for w, hh in ((-0.085, -0.015), (0.085, -0.015), (0.060, 0.030), (-0.060, 0.030))]
        m.put(S._orient(S.Chunk(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (0, 3, 2, 1), (4, 5, 6, 7)], 21 if i % 2 else 7, None, 20)), f, mir=True)
    m.prox((cx, cy, cz), (0.32, 0.96, 0.28), mir=True)
    m.put(S.slab([(cy - 0.62, cz - 0.10), (cy + 0.58, cz - 0.10), (cy + 0.70, cz + 0.06), (cy + 0.40, cz + 0.17), (cy - 0.50, cz + 0.17), (cy - 0.74, cz + 0.06)], 0.70, 0, "yz", 0.02, (cx, 0, 0)), f, mir=True)
    for y in (cy - a, cy - 0.24, cy + 0.20, cy + a * 0.92):
        big = abs(y - cy) > 0.5
        m.put(disc((cx, y, cz - (0 if big else 0.06)), (1, 0, 0), 0.175 if big else 0.115, 0.74, 7 if big else 21, 8, 1, b=0.05), f, mir=True)
    m.put(tower([(0.44, 0.27, 0.36, 0.08, 0.06, cx), (0.66, 0.30, 0.34, 0.09, 0.08, cx), (0.78, 0.24, 0.26, 0.07, 0.10, cx)], 1), f, mir=True)
    m.put(S.slab([(-0.34, -0.16), (0.34, -0.16), (0.34, 0.16), (-0.34, 0.16)], 0.06, 4, "xy", 0.0).xform(S.rot_xyz((9, 0, 0)), (cx, cy - 0.60, cz + 0.375)), f, mir=True)
    m.put(plate(G.hazard(0.66, 0.30, 4, (0, 0), (4, 5), seed=19, wear=0.15), (cx, cy - 0.605, cz + 0.408), (1, 0, 0), (0, 0.988, 0.156), off=0.003), f, mir=True)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = Mech(NAME, PAL, ao=0.6, ao_scale=3.4)
    cnt, last = {}, 0
    for fn in (torso, furnace, backpack, jib, head, hair, right_arm, left_arm, legs):
        n = len(m.chunks)
        fn(m)
        cnt[fn.__name__] = sum(M._tri_count(c.f) for c in m.chunks[n:])
    m.ground_shade(0.0, 3.2, 0.72)
    ob = m.build(rig)
    if os.environ.get("TRIS"):
        print("ชิ้นส่วน", cnt, "รวม", sum(cnt.values()))
    if ob.data.validate(verbose=False):
        print("เมชมีหน้าเสีย")
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, META)
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


STRIDE, DUTY, STEP = 2.05, 0.60, 1.50
META = dict(height=6.5, radius=1.9, eye=5.3, walkSpeed=round(STRIDE / (DUTY * STEP), 2), boss=True, attacks=dict(
    pound=dict(dur=2.67, hit=[1.30], shape="slam", fwd=3.2, range=3.2, radius=3.2),
    doublepound=dict(dur=3.40, hit=[1.27, 2.10], shape="slam", fwd=3.0, range=3.2, radius=4.0),
    bucket=dict(dur=2.50, hit=[1.17], shape="arc", range=5.4, arc=170, lunge=0.6),
    stomp=dict(dur=2.50, hit=[1.23], shape="circle", range=7, radius=7),
    rain=dict(dur=3.10, hit=[1.33], shape="aoe", range=16, count=11, delay=1.0, radius=2.1),
    drill=dict(dur=3.0, hit=[1.50], shape="line", range=12, width=2.6)))


class Titan(Guard):
    """ช่องเพิ่ม: ram = ลูกตุ้มขึ้นราง (ม.)  pile = เข็มพุ่งออก (ม.)  spin = หมุนสว่าน (องศา)  lit/eye = ขนาดแสงเตา/ตา (1 = ปกติ)"""

    def solve(self, c, fk=None):
        B, loc = super().solve(c, fk)
        g = lambda k, d=0.0: float(np.ravel(c.get(k, d))[0])
        loc["prop.ram"] = np.array([0.0, g("ram"), 0.0])
        loc["prop.pile"] = np.array([0.0, g("pile"), 0.0])
        B["prop.pile"] = B["prop.pile"] @ A._R((0, 1, 0), g("spin"))
        return B, loc

    def bake(self, name, frames):
        """เหมือน Live.bake แต่เขียนขนาดของแสงเตา/ตาด้วย"""
        o = {"loop": False, "wind": (0, 0, 0), "grav": 1.0, "floor": True, "over": None, **self._opt}
        nf = len(frames)
        if o["over"]:
            frames = [(o["over"](i / max(1, nf - 1), dict(c)), fk) for i, (c, fk) in enumerate(frames)]
        sol = [self.solve(c, fk) for c, fk in frames]
        if self.sways and nf > 1:
            W = [self.world(B, loc) for B, loc in sol]
            for gi, sw in enumerate(self.sways):
                g = o["grav"].get(gi, 1.0) if isinstance(o["grav"], dict) else o["grav"]
                for (B, _), res in zip(sol, sw.run(self, W, o["loop"], o["wind"], g, o["floor"])):
                    for b, (Dp, Dn) in res.items():
                        R0 = self.rig.rest[b]
                        B[b] = (Dp @ R0).T @ Dn @ R0
        quats, locs = {n: [] for n in self.order}, {}
        for B, loc in sol:
            for n in self.order:
                q = Matrix(B[n]).to_quaternion()
                if quats[n] and quats[n][-1].dot(q) < 0:
                    q.negate()
                quats[n].append(q)
            for n, v in loc.items():
                locs.setdefault(n, []).append(v)
        g = lambda k: [float(np.ravel(c.get(k, 1.0))[0]) for c, _ in frames]
        cl = lambda v, hi: min(max(v, 0.001), hi)
        scl = dict(core=[cl(v, 1.28) for v in g("lit")], core2=[cl(v if v < 1 else 1 + (v - 1) * 0.80, 1.44) for v in g("lit")], eyes=[cl(v, 1.20) for v in g("eye")])
        act = A.write_action(self.rig.obj, name, quats, locs, scl)
        self.actions.append(act)
        return act


ADD = ("hip", "hrot", "chest", "head", "rh", "lh", "rf", "lf")


def ad(q, **kw):
    """ท่าเดิม + ส่วนต่าง: ช่องลำตัว/มือ/เท้าบวกเพิ่ม ช่องกลไก (door jaw lit eye pile ram jib sink) ตั้งค่าใหม่"""
    return A.merge(q, **{k: tuple(np.add(q[k], v)) if k in ADD else v for k, v in kw.items()})


def animate(rig):
    H = Titan(rig)
    hr = Sway([[f"{k}{j}" for j in (1, 2, 3)] for k in HAIR], freq=(7.0, 4.5, 3.2), drag=2.6, grav=9.0, link=True, limit=55, floor=0.12, caps=[("chest", (0, 0.35, 3.7), "chest", (0, 0.30, 4.7), 1.02), ("hips", (0, 0.10, 2.4), "chest", (0, 0.10, 3.3), 0.72)])
    hk = Sway([["hk1", "hk2"]], freq=(3.4, 2.8), drag=3.0, grav=9.8, floor=0.2, limit=55)
    H.setup([hr, hk], dict(door=[("door.L", (0, 0, 1), 1.0), ("door.R", (0, 0, 1), -1.0)], jaw=[("jaw", (1, 0, 0), 1.0)], jib=[("jib", (0.9, -0.35, 0.0), 1.0)], ram=[], pile=[], spin=[], lit=[], eye=[]))
    H.zero.update(lit=(1.0,), eye=(1.0,))
    H.ball = 1.10 / H.scale
    H.follow = [("paul.L", "upperarm.L", 0.42), ("paul.R", "upperarm.R", 0.42)]
    P, K = H.at, A.K
    PL = dict(RH=(2.05, 0.35, 2.66), RA=(0.02, 0.0, -1.0), RW=(0.0, 1.0, 0.0), RE=(0.85, -0.55, 0.0))    # โครงตอกปักพื้นอยู่กับที่
    B = P(HIP=(0, 0, -0.16), hrot=(-6, 3, 0), chest=(4, 7, 0), head=(3, -4, 0), RF=(1.02, 0.30, -14), LF=(-1.02, -0.20, 14), RK=(0.3, 1, 0), LK=(-0.3, 1, 0), **PL,
          LH=(-2.36, 0.56, 2.14), LA=(-0.10, 0.10, -0.99), LW=(-0.92, 0.38, 0.12), LE=(-0.8, -0.8, 0), door=(4.0,))
    osc = lambda p, k=1, ph=0.0: math.sin(TAU * (p * k + ph))
    F0 = dict(RF=(1.02, 0.30, -14), LF=(-1.02, -0.20, 14))

    def idle(p):
        """ยืนปักโครงตอกเหมือนไม้เท้า เตาหายใจเข้าออก บุ้งกี๋ขยับ ลูกตุ้มไต่รางขึ้นนิดแล้ววาง"""
        w = osc(p)
        q = P(B, HIP=(0.035 * osc(p, 1, 0.1), 0, -0.17 + 0.030 * osc(p, 1, 0.05)), hrot=(-6 + 1.2 * osc(p, 1, 0.1), 3, 0.8 * osc(p, 1, 0.1)))
        return P(q, chest=(4 - 1.5 * osc(p, 1, 0.05), 7 + 1.8 * osc(p, 1, 0.55), -0.8 * osc(p, 1, 0.1)), head=(3 + 7 * osc(p, 1, 0.8), -4 - 1.5 * osc(p, 1, 0.5), 2 * osc(p, 1, 0.9)), **F0,
                 **PL, LH=(-2.36, 0.56 + 0.05 * w, 2.14 + 0.05 * osc(p, 1, 0.9)), LA=(-0.10, 0.10 + 0.07 * osc(p, 1, 0.8), -0.99), LW=(-0.92, 0.38, 0.12),
                 door=(5 + 4 * osc(p, 1, 0.6),), lit=(1.0 + 0.05 * osc(p, 2, 0.2),), jaw=(2 + 2 * osc(p, 1, 0.6),), ram=(0.16 * smooth(0.1, 0.62, p) * smooth(0.80, 0.72, p),), jib=(0.8 * osc(p, 1, 0.35),))

    H.func("idle", 2.8, idle)
    B = {**H.zero, **A.DEFAULT, **B, **idle(0.0)}

    def move(p):
        """เดินกระทืบหนัก ยกโครงตอกพ้นพื้น ไหล่โยก สลิงแกว่ง"""
        w, dn = osc(p, 1, 0.02), osc(p, 2, 0.12)
        q = P(B, HIP=(-0.13 * osc(p, 1, -0.05), 0.02, -0.17 - 0.075 * dn), hrot=(5 * w, 6, 3.2 * osc(p, 1, -0.05)))
        rf = H.gaitfoot(p, STRIDE, 0.46, DUTY, 0.98 / H.scale, -8, 9, 7)
        lf = H.gaitfoot(p + 0.5, STRIDE, 0.46, DUTY, -0.98 / H.scale, 8, 9, 7)
        q.update(rf=rf[0], rfr=rf[1], lf=lf[0], lfr=lf[1])
        return P(q, chest=(-9 * w, 9 + 2 * osc(p, 2, 0.3), -3 * osc(p, 1, -0.05)), head=(4 * w, -10 - 1.5 * osc(p, 2, 0.35), 0), RH=(2.10, 0.42 - 0.34 * w, 3.06 - 0.06 * dn), RA=(0.05, 0.10 - 0.10 * w, -0.99), RW=(0, 1, 0.10),
                 LH=(-2.46, 0.45 + 0.55 * w, 2.28 + 0.10 * abs(w)), LA=(-0.16, 0.10 + 0.30 * w, -0.95), LW=(-0.95, 0.30, 0.10), door=(8 + 4 * osc(p, 2, 0.2),), jaw=(4 + 3 * osc(p, 2, 0.4),), ram=(0.05 + 0.05 * osc(p, 2, 0.3),), jib=(2.5 * osc(p, 2, 0.35),))

    H.func("move", STEP, move)

    def ratchet(t0, t1, top, n=4):
        """ลูกตุ้มไต่รางเป็นจังหวะกระตุก (เวลา -> เมตร)"""
        def f(t):
            x = min(max((t - t0) / (t1 - t0), 0), 1) * n
            i = min(int(x), n - 1)
            return top * (i + smooth(0.0, 0.55, x - i)) / n if x < n else top
        return f

    def shake(t0, t1, amp, k=1.0):
        def f(t, c):
            a = smooth(t0, t0 + 0.05, t) * smooth(t1, t0 + 0.08, t) * amp
            if a > 0.01:
                c["chest"] = tuple(np.add(c["chest"], (1.0 * a * math.sin(t * 57 * k), 1.4 * a * math.sin(t * 71 * k), 0.8 * a * math.sin(t * 63 * k))))
                c["jib"] = (float(np.ravel(c["jib"])[0]) + 3.2 * a * math.sin(t * 34),)
            return c
        return f

    # ---- pound: ชูโครงตอกตั้งตรง ลูกตุ้มไต่ขึ้นสุดราง ปักลงหน้าตัว แล้วลูกตุ้มกระแทกเข็มจมดิน
    P1 = P(B, HIP=(-0.10, -0.12, -0.10), hrot=(-14, -2, -3), chest=(-10, -4, -3), head=(18, 2, 0), RH=(1.72, 0.80, 3.95), RA=(0.02, 0.10, -0.99), RW=(-0.10, 0.99, 0.10), LH=(-2.05, 0.95, 2.35), LA=(-0.10, 0.45, -0.88), LW=(-0.75, 0.60, 0.40), door=(30.0,), jaw=(6.0,), lit=(1.05,), **F0)
    P2 = P(P1, HIP=(-0.16, -0.24, 0.0), hrot=(-20, -5, -4), chest=(-16, -9, -4), head=(28, 6, 2), RH=(1.42, 1.15, 4.75), RA=(-0.02, 0.20, -0.98), RW=(-0.20, 0.96, 0.20), LH=(-1.90, 1.25, 2.60), LA=(-0.10, 0.62, -0.78), LW=(-0.75, 0.50, 0.50), door=(62.0,), jaw=(14.0,), lit=(1.15,))
    D1 = P(B, HIP=(0.10, 0.38, -0.62), hrot=(18, 12, 2), chest=(16, 20, 2), head=(-20, -22, 0), RH=(0.62, 2.38, 2.44), RA=(0.0, 0.04, -1.0), RW=(-0.45, 0.89, 0.04), RE=(1, 0.0, 0.5), LH=(-2.35, -0.10, 2.55), LA=(-0.55, -0.50, -0.67), LW=(-0.70, 0.70, 0.05), RF=(1.10, 0.75, -10), LF=(-1.10, -0.55, 18), door=(70.0,), jaw=(10.0,), lit=(1.2,))
    D2 = ad(D1, hip=(0, 0, -0.030), chest=(1, 5, 0), pile=(0.58,), door=(105.0,), jaw=(24.0,), lit=(1.35,))
    rt = ratchet(0.40, 1.02, 1.55)

    def pound(p, c):
        t = p * 2.67
        c["ram"] = (rt(t) if t < 1.20 else 1.55 + (-0.58 - 1.55) * ((t - 1.20) / 0.10) ** 2 if t < 1.30 else -0.58 + 0.20 * max(0.0, math.sin(math.pi * (t - 1.30) / 0.24)) * (t < 1.54) if t < 2.0 else -0.58 * smooth(2.45, 2.0, t),)
        c["pile"] = (0.0 if t < 1.27 else 0.58 * smooth(1.265, 1.30, t) * smooth(2.45, 2.0, t),)
        return shake(1.30, 1.85, 1.6)(t, c)

    H.clip("pound", [K(0, base=B), K(0.43, "io", base=P1), K(0.93, "out", base=P2), K(1.03, "hold", base=P2), K(1.17, "in", base=D1), K(1.30, "lin", base=ad(D1, hip=(0, 0, 0.012))), K(1.37, "out", base=D2), K(1.90, "io", base=ad(D2, door=(70.0,), jaw=(8.0,))), K(2.17, "io", base=P(P1, RH=(1.55, 1.10, 3.60))), K(2.67, "io", base=B)], over=pound)

    # ---- doublepound: สองแขนฟาดลงพร้อมกัน แล้วลูกตุ้มไต่สุดรางกระแทกซ้ำแรงกว่าเดิม
    U1 = P(B, HIP=(0, -0.18, 0.02), hrot=(0, -5, 0), chest=(0, -8, 0), head=(0, 4, 0), RH=(1.62, 0.70, 4.55), RA=(0.04, 0.12, -0.99), RW=(0, 0.99, 0.12), LH=(-1.85, 0.62, 4.95), LA=(-0.18, 0.30, 0.94), LW=(-0.80, 0.55, -0.20), LE=(-1, 0.1, 0), door=(30.0,), jaw=(8.0,), **F0)
    U2 = P(U1, HIP=(0, -0.30, 0.06), hrot=(0, -8, 0), chest=(0, -13, 0), head=(0, 10, 0), RH=(1.45, 0.75, 5.10), LH=(-1.65, 0.45, 5.35), LA=(-0.10, -0.10, 0.99), door=(66.0,), jaw=(20.0,), lit=(1.15,))
    V1 = P(B, HIP=(0, 0.42, -0.86), hrot=(4, 16, 0), chest=(4, 26, 0), head=(-4, -34, 0), RH=(0.98, 2.28, 2.36), RA=(0.0, 0.05, -1.0), RW=(-0.20, 0.97, 0.05), RE=(1, 0.0, 0.5), LH=(-0.98, 2.42, 1.30), LA=(0.10, 0.62, -0.78), LW=(-0.98, 0.10, -0.05), LE=(-1, 0.1, 0.5), RF=(1.20, 0.50, -14), LF=(-1.20, 0.10, 16), door=(30.0,), jaw=(26.0,), lit=(1.0,))
    V2 = P(V1, HIP=(0.04, 0.36, -0.74), chest=(2, 18, 0), head=(-4, -20, 0), RH=(0.98, 2.24, 2.44), LH=(-1.35, 2.10, 1.62), LA=(-0.10, 0.62, -0.78), door=(100.0,), jaw=(10.0,), lit=(1.40,))
    V3_ = P(V1, HIP=(0.02, 0.46, -0.98), chest=(4, 32, 0), head=(-4, -30, 0), RH=(0.98, 2.30, 2.32), LH=(-1.15, 2.30, 1.30), pile=(0.60,), door=(112.0,), jaw=(28.0,), lit=(1.5,))
    rt2 = ratchet(1.40, 1.94, 1.75, 5)

    def dbl(p, c):
        t = p * 3.40
        up = 0.9 * smooth(0.45, 0.95, t)
        r = up if t < 1.17 else up + (-0.10 - up) * ((t - 1.17) / 0.10) ** 2 if t < 1.27 else -0.10 + 0.10 * smooth(1.27, 1.40, t) if t < 1.40 else rt2(t) if t < 2.00 else 1.75 - 2.35 * ((t - 2.00) / 0.10) ** 2 if t < 2.10 else -0.60 + 0.24 * max(0.0, math.sin(math.pi * (t - 2.10) / 0.26)) * (t < 2.36) if t < 2.7 else -0.60 * smooth(3.15, 2.7, t)
        c["ram"] = (r,)
        c["pile"] = (0.0 if t < 2.07 else 0.60 * smooth(2.065, 2.10, t) * smooth(3.15, 2.7, t),)
        return shake(2.10, 2.75, 2.4)(t, shake(1.27, 1.55, 1.4)(t, c))

    H.clip("doublepound", [K(0, base=B), K(0.47, "io", base=U1), K(0.97, "out", base=U2), K(1.10, "hold", base=U2), K(1.27, "in", base=V1), K(1.40, "out", base=ad(V1, hip=(0, 0, 0.02))), K(1.90, "io", base=V2), K(2.00, "hold", base=V2), K(2.13, "in", base=V3_), K(2.23, "out", base=ad(V3_, hip=(0, 0, 0.02))), K(2.70, "io", base=ad(V3_, door=(70.0,), jaw=(8.0,), lit=(1.0,))), K(2.97, "io", base=P(P1, RH=(1.60, 1.05, 3.55))), K(3.40, "io", base=B)], over=dbl)

    # ---- bucket: ปักโครงตอกเป็นหลัก เหวี่ยงบุ้งกี๋กวาดต่ำจากซ้ายไปขวา
    def swing(a, r, z, el, **kw):
        """บุ้งกี๋บนวงรอบไหล่: a = มุม (180 ซ้าย 90 หน้า 0 ขวา) ปากหันตามทิศกวาด"""
        q = math.radians(a)
        k = A_unit(V3(math.cos(q) * math.cos(el), math.sin(q) * math.cos(el), math.sin(el)))
        o = V3(math.sin(q), -math.cos(q), 0)
        return dict(LH=(r * math.cos(q) - 0.35, r * math.sin(q) + 0.35, z), LA=tuple(k), LW=tuple(np.cross(o, k)), **kw)

    Q1 = P(B, HIP=(-0.08, -0.05, -0.18), hrot=(10, 2, 2), chest=(14, 4, 3), head=(-16, -4, 0), **PL, **F0, **swing(172, 2.15, 2.75, -0.55), door=(14.0,), jaw=(6.0,))
    Q2 = P(B, HIP=(-0.20, -0.14, -0.34), hrot=(26, 2, 4), chest=(30, 2, 5), head=(-44, -6, 0), **PL, **F0, **swing(205, 2.20, 2.85, -0.25), LE=(-0.6, -0.9, 0), door=(34.0,), jaw=(16.0,), lit=(1.1,))
    Q3 = P(B, HIP=(0.06, 0.38, -0.52), hrot=(-8, 12, -2), chest=(-12, 20, -3), head=(12, -22, 0), **PL, RF=(1.02, 0.30, -14), LF=(-1.02, 0.45, 8), **swing(94, 2.30, 1.75, -0.30), LE=(-0.9, 0.1, 0.5), door=(40.0,), jaw=(22.0,))
    Q4 = P(B, HIP=(0.18, 0.34, -0.46), hrot=(-26, 10, -4), chest=(-28, 14, -5), head=(30, -14, 0), **PL, RF=(1.02, 0.30, -14), LF=(-1.02, 0.45, 8), **swing(42, 2.05, 1.95, -0.16), LE=(-0.4, 0.8, 0.6), door=(30.0,), jaw=(14.0,))
    H.clip("bucket", [K(0, base=B), K(0.43, "io", base=Q1), K(0.93, "out", base=Q2), K(1.03, "io", base=ad(Q2, chest=(2, 0, 0))), K(1.17, "in", base=Q3), K(1.30, "out", base=Q4), K(1.60, "out", base=ad(Q4, chest=(-4, -2, 0))), K(2.50, "io", base=B)], over=lambda p, c: shake(1.17, 1.45, 0.8)(p * 2.5, c))

    # ---- stomp: ยันโครงตอก ยกตีนตะขาบซ้ายสูง กระทืบพื้นพร้อมลูกตุ้ม
    M1 = P(B, HIP=(0.30, -0.10, -0.10), hrot=(-4, -2, 6), chest=(-4, 0, 4), head=(6, 0, 0), **PL, RF=(1.02, 0.30, -14), LF=(-0.98, 0.35, 10, -4, 0.65), LH=(-2.45, 0.30, 2.85), LA=(-0.55, 0.25, -0.80), LW=(-0.55, 0.80, 0.10), door=(24.0,), jaw=(6.0,))
    M2 = P(B, HIP=(0.36, -0.20, -0.02), hrot=(-6, -8, 9), chest=(-6, -6, 6), head=(8, 6, 0), **PL, RF=(1.02, 0.30, -14), LF=(-0.95, 0.72, 8, -10, 1.42), LH=(-2.55, 0.10, 3.45), LA=(-0.75, 0.10, -0.60), LW=(-0.40, 0.85, 0.30), door=(58.0,), jaw=(18.0,), lit=(1.15,))
    M3 = P(B, HIP=(-0.12, 0.16, -0.66), hrot=(4, 12, -3), chest=(2, 20, -2), head=(-4, -26, 0), **PL, RF=(1.02, 0.30, -14), LF=(-1.08, 0.55, 10), LH=(-2.35, 0.55, 1.95), LA=(-0.45, 0.10, -0.88), LW=(-0.70, 0.70, 0.30), door=(92.0,), jaw=(26.0,), lit=(1.35,))

    def stp(p, c):
        t = p * 2.5
        r = 1.35 * smooth(0.35, 0.95, t)
        c["ram"] = (r if t < 1.13 else r * (1 - ((t - 1.13) / 0.10) ** 2) if t < 1.23 else 0.18 * max(0.0, math.sin(math.pi * (t - 1.23) / 0.22)) * (t < 1.45),)
        return shake(1.23, 1.85, 2.2)(t, c)

    H.clip("stomp", [K(0, base=B), K(0.43, "io", base=M1), K(0.93, "out", base=M2), K(1.07, "io", base=ad(M2, lf=(0, 0, 0.02))), K(1.23, "in", base=M3), K(1.33, "out", base=ad(M3, hip=(0, 0, -0.02))), K(1.80, "io", base=ad(M3, hip=(0, 0, 0.03), door=(50.0,), jaw=(6.0,))), K(2.50, "io", base=B)], over=stp)

    # ---- rain: ขดตัวกลั้นไฟ แล้วแอ่นอกเปิดเตาพ่นผลึกขึ้นฟ้า
    N1 = P(B, HIP=(0, -0.06, -0.62), hrot=(0, 10, 0), chest=(0, 26, 0), head=(0, -10, 0), **PL, LH=(-1.45, 1.35, 2.30), LA=(0.62, 0.35, -0.70), LW=(-0.30, 0.92, 0.20), door=(0.0,), lit=(0.70,), jaw=(0.0,), eye=(0.8,), RF=(1.02, 0.30, -14), LF=(-1.12, -0.10, 16))
    N2 = P(B, HIP=(0, 0.10, 0.02), hrot=(0, -8, 0), chest=(0, -16, 0), head=(0, -8, 0), RH=(2.45, 0.30, 3.95), RA=(0.30, 0.05, -0.95), RW=(0.10, 0.99, 0.10), LH=(-2.45, 0.35, 4.55), LA=(-0.62, 0.15, 0.77), LW=(-0.55, 0.70, -0.45), LE=(-1, -0.4, -0.4), door=(115.0,), lit=(1.55,), jaw=(28.0,), eye=(1.2,), RF=(1.02, 0.30, -14), LF=(-1.12, -0.10, 16))

    def rain(p, c):
        t = p * 3.1
        a = smooth(0.55, 0.95, t) * smooth(1.20, 1.10, t)
        if a > 0:
            c["chest"] = tuple(np.add(c["chest"], (1.1 * a * math.sin(t * 60), 0.9 * a * math.sin(t * 75), 0)))
        b_ = smooth(1.30, 1.38, t) * smooth(2.25, 2.0, t)
        c["lit"] = (float(np.ravel(c["lit"])[0]) + 0.10 * b_ * math.sin(t * 40),)
        c["ram"] = (1.7 * smooth(1.18, 1.36, t) * smooth(2.55, 2.1, t),)
        return shake(1.33, 2.25, 1.6)(t, c)

    H.clip("rain", [K(0, base=B), K(0.60, "io", base=N1), K(1.13, "out", base=ad(N1, hip=(0, 0, -0.02), chest=(0, 4, 0), lit=(0.55,))), K(1.33, "in3", base=N2), K(1.50, "out", base=ad(N2, chest=(0, -4, 0))), K(2.20, "io", base=ad(N2, chest=(0, 2, 0), lit=(1.35,))), K(3.10, "io", base=B)], over=rain)

    # ---- drill: ปรับโครงตอกนอนราบ สว่านหมุนเร่ง แล้วยิงเข็มพุ่งเป็นเส้น
    E1 = P(B, HIP=(0.02, -0.14, -0.36), hrot=(-16, 2, 0), chest=(-12, 6, 0), head=(26, -6, 0), RH=(2.05, 0.20, 2.95), RA=(-0.02, 0.92, -0.40), RW=(0.0, 0.40, 0.92), RE=(0.9, -0.6, -0.2), LH=(-1.70, 1.55, 2.65), LA=(0.20, 0.85, -0.48), LW=(-0.80, 0.35, 0.45), RF=(1.12, -0.55, -34), LF=(-1.05, 0.70, 6), door=(40.0,), jaw=(6.0,))
    E2 = P(E1, HIP=(0.04, -0.34, -0.46), hrot=(-24, 2, 0), chest=(-20, 6, 0), head=(42, -8, 0), RH=(1.95, -0.50, 2.80), RA=(-0.13, 0.955, -0.26), RW=(-0.03, 0.26, 0.965), LH=(-1.35, 1.75, 2.75), door=(88.0,), jaw=(14.0,), lit=(1.3,), pile=(-0.20,))
    E3 = P(B, HIP=(0.0, 0.58, -0.62), hrot=(20, 10, 0), chest=(20, 12, 0), head=(-38, -20, 0), RH=(1.02, 2.32, 2.45), RA=(-0.25, 0.96, -0.13), RW=(-0.03, 0.13, 0.99), RE=(0.9, -0.2, 0.4), LH=(-2.35, -0.30, 2.70), LA=(-0.60, -0.55, -0.58), LW=(-0.60, 0.78, -0.10), RF=(1.12, -0.55, -34), LF=(-1.05, 0.70, 6), door=(110.0,), jaw=(26.0,), lit=(1.45,), pile=(1.05,))

    def drl(p, c):
        t = p * 3.0
        # มุมหมุน: เร่ง -> คงที่ -> ผ่อน จบครบรอบพอดี
        v = lambda x: smooth(0.45, 1.35, x) * smooth(2.65, 2.0, x)
        n = 90
        xs = np.linspace(0, 3.0, n + 1)
        cum = np.r_[0, np.cumsum([(v(a) + v(b)) / 2 * 3.0 / n for a, b in zip(xs[:-1], xs[1:])])]
        c["spin"] = (float(np.interp(t, xs, cum) / cum[-1] * 360 * 13),)
        r = 1.55 * smooth(0.55, 1.15, t)
        c["ram"] = (r if t < 1.40 else r - (1.55 + 0.55) * ((t - 1.40) / 0.10) ** 2 if t < 1.50 else -0.55 * smooth(2.6, 2.1, t),)
        a = smooth(0.8, 1.3, t) * smooth(1.45, 1.38, t)
        c["rh"] = tuple(np.add(c["rh"], (0.004 * a * math.sin(t * 90), 0, 0.004 * a * math.sin(t * 77))))
        return shake(1.50, 2.05, 1.6)(t, c)

    H.clip("drill", [K(0, base=B), K(0.57, "io", base=E1), K(1.13, "out", base=E2), K(1.37, "io", base=ad(E2, hip=(0, -0.012, 0))), K(1.50, "in", base=E3), K(1.60, "out", base=ad(E3, hip=(0, 0.01, 0))), K(2.00, "io", base=ad(E3, chest=(-2, 2, 0), door=(60.0,), jaw=(8.0,))), K(2.40, "io", base=P(E1, pile=(0.0,), RH=(1.95, 0.60, 3.10))), K(3.0, "io", base=B)], over=drl)

    # ---- roar / stagger / death / hit / spawn
    R1 = P(B, HIP=(0, -0.06, -0.48), hrot=(0, 8, 0), chest=(0, 20, 0), head=(0, -4, 0), **PL, LH=(-1.80, 1.05, 2.20), LA=(0.30, 0.45, -0.84), LW=(-0.60, 0.78, 0.20), door=(0.0,), lit=(0.8,), **F0)
    R2 = P(B, HIP=(0, 0.14, -0.10), hrot=(0, 0, 0), chest=(0, -8, 0), head=(0, -14, 0), RH=(2.35, 0.40, 3.30), RA=(0.10, 0.05, -0.99), LH=(-2.55, 0.35, 3.20), LA=(-0.70, 0.30, -0.65), LW=(-0.50, 0.75, 0.42), LE=(-1, -0.5, 0.2), door=(112.0,), lit=(1.5,), jaw=(32.0,), eye=(1.25,), **F0)

    def ror(p, c):
        t = p * 2.1
        bang = 0.0
        for t0 in (0.95, 1.25):
            bang += smooth(t0 - 0.20, t0 - 0.05, t) * (1 - min(max((t - t0 + 0.05) / 0.08, 0), 1) ** 2)
        c["ram"] = (1.1 * bang,)
        a = smooth(0.72, 0.82, t) * smooth(1.62, 1.45, t)
        c["head"] = tuple(np.add(c["head"], (3.0 * a * math.sin(t * 48), 2.0 * a * math.sin(t * 60), 0)))
        return shake(0.78, 1.60, 1.5)(t, c)

    H.clip("roar", [K(0, base=B), K(0.50, "io", base=R1), K(0.63, "hold", base=R1), K(0.80, "out3", base=R2), K(1.50, "io", base=ad(R2, chest=(0, -4, 0))), K(2.10, "io", base=B)], over=ror)

    T1 = P(B, HIP=(0.05, -0.30, -0.12), hrot=(6, -8, 4), chest=(8, -12, 5), head=(6, -14, 6), RH=(2.20, 0.10, 3.05), RA=(0.20, 0.20, -0.96), LH=(-2.55, 0.10, 3.05), LA=(-0.70, 0.30, -0.65), RF=(1.02, 0.15, -14), LF=(-1.02, -0.45, 14, -4, 0.10), door=(70.0,), lit=(1.2,), jaw=(24.0,))
    T2 = P(B, HIP=(0.14, 0.10, -1.02), hrot=(4, 13, 5), chest=(4, 18, 5), head=(-6, -20, 10), RH=(1.72, 1.25, 2.52), RA=(0.06, -0.10, -0.99), RW=(-0.10, 0.99, -0.10), RE=(1, -0.2, 0.3), LH=(-1.75, 1.25, 1.10), LA=(-0.15, 0.55, -0.82), LW=(-0.95, 0.10, 0.20), RF=(1.15, 0.55, -16), LF=(-1.10, -0.55, 12, 16), RK=(0.6, 1, 0), LK=(-0.5, 1, 0), door=(26.0,), lit=(0.45,), jaw=(20.0,), eye=(0.55,), jib=(12.0,))
    H.clip("stagger", [K(0, base=B), K(0.13, "out", base=T1), K(0.57, "in", base=T2), K(0.73, "out", base=ad(T2, hip=(0, 0, 0.03), jib=(-8.0,))), K(1.60, "io", base=ad(T2, hip=(0, 0, -0.012), chest=(0, 4, 1), head=(5, 9, 3), jib=(-6.0,))), K(2.40, "io", base=B)], over=lambda p, c: shake(0.57, 1.05, 1.6)(p * 2.4, {**c, "lit": (float(np.ravel(c["lit"])[0]) * (1 + 0.25 * math.sin(p * 2.4 * 31) * smooth(0.6, 0.8, p * 2.4) * smooth(1.9, 1.6, p * 2.4)),)}))

    X1 = P(B, HIP=(0, -0.26, -0.06), hrot=(-4, -8, -3), chest=(-6, -16, -4), head=(-6, -18, -8), RH=(2.45, 0.25, 3.75), RA=(0.35, 0.10, -0.93), LH=(-2.55, 0.30, 4.10), LA=(-0.70, 0.30, 0.62), LW=(-0.50, 0.70, -0.45), door=(115.0,), lit=(1.65,), jaw=(34.0,), eye=(1.3,), **F0)
    X2 = P(B, HIP=(0.02, 0.05, -1.18), hrot=(-4, 10, -3), chest=(-6, 16, -4), head=(-6, 14, -8), RH=(2.10, 1.00, 2.40), RA=(0.20, 0.35, -0.91), RW=(-0.10, 0.92, 0.35), LH=(-2.10, 1.05, 1.55), LA=(-0.30, 0.60, -0.74), LW=(-0.90, 0.20, 0.35), RF=(1.15, -0.10, -14, 34), LF=(-1.15, -0.25, 14, 36), RK=(0.35, 1, -0.4), LK=(-0.35, 1, -0.4), door=(60.0,), lit=(0.7,), jaw=(20.0,), eye=(0.8,), jib=(10.0,))
    X3 = P(B, HIP=(0.04, 0.35, -1.46), hrot=(-6, 46, -5), chest=(-8, 30, -5), head=(-14, -6, -8), RH=(1.95, 2.10, 0.62), RA=(0.42, 0.90, -0.06), RW=(-0.06, 0.09, 0.99), RE=(0.9, -0.1, 0.8), LH=(-1.95, 2.15, 0.78), LA=(-0.30, 0.94, -0.12), LW=(-0.95, -0.30, 0.0), LE=(-0.9, -0.1, 0.8), RF=(1.15, -1.05, -14, 62), LF=(-1.15, -1.20, 14, 64), RK=(0.35, 1, -0.8), LK=(-0.35, 1, -0.8), door=(40.0,), lit=(0.02,), jaw=(24.0,), eye=(0.02,), jib=(46.0,))

    def dth(p, c):
        t = p * 3.0
        c["lit"] = (max(0.02, float(np.ravel(c["lit"])[0]) * (1 + 0.22 * math.sin(t * 37) * smooth(0.3, 0.5, t) * smooth(1.9, 1.6, t))),)
        return shake(1.93, 2.35, 1.6)(t, shake(1.10, 1.40, 1.2)(t, shake(0.20, 0.65, 1.2)(t, c)))

    H.clip("death", [K(0, base=B), K(0.27, "out", base=X1), K(0.67, "io", base=ad(X1, chest=(-2, -4, -2))), K(1.10, "in", base=X2), K(1.40, "io", base=ad(X2, chest=(0, -3, 0), jib=(-4.0,))), K(1.93, "in3", base=X3), K(2.07, "out", base=ad(X3, hip=(0, 0, 0.022), chest=(0, -3, 0), jib=(8.0,))), K(2.27, "in", base=X3), K(3.0, "out", base=ad(X3, jib=(3.0,)))], over=dth)

    H.clip("hit", [K(0, base=B), K(0.07, "out", base=ad(B, hip=(0, -0.03, -0.01), hrot=(-5, -4, -2), chest=(-6, -7, -3), head=(-6, -8, -4), door=(26.0,), jaw=(14.0,), lit=(1.2,), jib=(-6.0,))), K(0.40, "io", base=B)])

    Y1 = P(B, HIP=(0, 0, -0.20), chest=(0, 12, 0), head=(0, 16, 0), RH=(1.70, 0.80, 4.30), RA=(0.0, 0.06, -1.0), LH=(-1.70, 0.75, 4.70), LA=(0.10, 0.25, 0.96), LW=(-0.80, 0.55, -0.10), LE=(-1, 0.1, 0), door=(0.0,), lit=(0.5,), sink=(7.4,), eye=(1.0,), **F0)
    Y2 = P(B, HIP=(0, 0.20, -0.72), hrot=(0, 12, 0), chest=(0, 20, 0), head=(0, -26, 0), RH=(1.95, 1.10, 2.58), LH=(-1.85, 1.45, 1.55), LA=(-0.10, 0.62, -0.78), LW=(-0.95, 0.15, 0.10), door=(105.0,), lit=(1.45,), jaw=(28.0,), RF=(1.20, 0.40, -16), LF=(-1.20, -0.10, 16))

    def spw(p, c):
        t = p * 2.0
        c["ram"] = (1.5 * smooth(0.2, 0.9, t) * (1 - min(max((t - 1.13) / 0.10, 0), 1) ** 2),)
        if t < 1.05:
            c["chest"] = tuple(np.add(c["chest"], (1.3 * math.sin(t * 50), 1.0 * math.sin(t * 63), 0)))
        return shake(1.23, 1.65, 1.8)(t, c)

    H.clip("spawn", [K(0, base=Y1), K(0.93, "io", base=ad(Y1, sink=(0.0,))), K(1.07, "out", base=P(Y1, sink=(0.0,), HIP=(0, 0, 0.06), chest=(0, -4, 0), head=(0, 0, 0))), K(1.23, "in", base=Y2), K(1.50, "out", base=ad(Y2, hip=(0, 0, 0.02), chest=(0, -4, 0), door=(75.0,), jaw=(12.0,))), K(2.0, "io", base=B)], over=spw, floor=False)
    return H


if __name__ == "__main__":
    build()
