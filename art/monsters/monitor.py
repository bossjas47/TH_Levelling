"""พญาตะกวดท่อ (บอสแรงค์ E) - ตะกวดยักษ์ที่โตมากับตลาดนัดซึ่งจมลงท่อ เกล็ดดำงอกทับซากแผงลอยจนติดแน่นเป็นกระดอง
โครงเหล็กแผง สังกะสี ร่มแม่ค้าหักที่กางเป็นพัดหลังหัว ป้ายนีออนรูปชามที่ยังกะพริบ ผ้าใบริ้วขาด โซ่ขาดครึ่งท่อน
ลำคอปริเรืองเขียวเพราะกลืนพิษไว้ ตาซ้ายบอดเป็นแผลเรือง ปลายหางมีฝาท่อเหล็กครึ่งซีกฝังแน่นเหมือนขวาน"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

NAME = "monitor"
PAL = {0: "#615866", 1: "#17141d", 2: "#8a7f70", 3: "#8f2f2a", 4: "#b0836d", 5: "#5a2334", 6: "#37333f", 7: "#6e4631", 8: "#dccfae", 9: "#a8332c",
       20: "#45404d", 21: "#7e4c33", 22: "#5c5f6b", 23: "#4e4e58", 24: "#c8ff6a", 25: "#ff7d33"}
SKIN, DARK, KEEL, RED, CREAM, MOUTH, SOOT, RUST, TOOTH, PLASTIC = range(10)
CLAW, RUSTG, ZINC, IRON, GLOW, NEON = 20, 21, 22, 23, 24, 25

# หัวออกแบบที่ขนาดจริงของสัตว์ แล้วขยายรอบข้อต่อคอให้ใหญ่เกินจริง
HK, HO, HW = 1.42, S.v3((0, -2.02, 1.38)), S.v3((0, -2.12, 1.50))


def HP(p):
    return HW + (S.v3(p) - HO) * HK


BONES = {
    "root": (None, (0, 0, 0), (0, 0.4, 0)),
    "hips": ("root", (0, 1.12, 1.02), (0, 0.55, 1.08)),
    "spine1": ("hips", (0, 0.55, 1.08), (0, 0.00, 1.14)),
    "spine2": ("spine1", (0, 0.00, 1.14), (0, -0.55, 1.19)),
    "chest": ("spine2", (0, -0.55, 1.19), (0, -1.15, 1.22)),
    "neck1": ("chest", (0, -1.15, 1.26), (0, -1.64, 1.38)),
    "neck2": ("neck1", (0, -1.64, 1.38), tuple(HW)),
    "head": ("neck2", tuple(HW), tuple(HP((0, -3.08, 1.26)))),
    "jaw": ("head", tuple(HP((0, -2.16, 1.26))), tuple(HP((0, -3.02, 1.15)))),
    "throat": ("neck2", (0, -1.80, 1.26), (0, -1.92, 0.96)),
    "tongue1": ("jaw", tuple(HP((0, -2.34, 1.20))), tuple(HP((0, -2.62, 1.19)))),
    "tongue2": ("tongue1", tuple(HP((0, -2.62, 1.19))), tuple(HP((0, -2.90, 1.18)))),
    # ซากแผงลอยบนหลัง
    "stall": ("spine2", (0, -0.20, 1.50), (0, -0.20, 1.80)),
    "umb1": ("stall", (0.10, 0.05, 1.50), (0.34, 0.24, 2.02)),
    "umb2": ("umb1", (0.34, 0.24, 2.02), (0.42, 0.02, 2.20)),
    "sign": ("stall", (-0.42, 0.02, 1.52), (-0.60, 0.00, 1.95)),
    "neon": ("sign", (-0.60, 0.00, 1.95), (-0.60, -0.10, 1.95)),
    "tarp1": ("spine1", (0, 0.42, 1.55), (0, 0.85, 1.52)),
    "tarp2": ("tarp1", (0, 0.85, 1.52), (0, 1.30, 1.42)),
    "tarp3": ("tarp2", (0, 1.30, 1.42), (0, 1.72, 1.18)),
    "chain1": ("chest", (0.62, -1.02, 1.34), (0.72, -1.10, 1.02)),
    "chain2": ("chain1", (0.72, -1.10, 1.02), (0.76, -1.12, 0.70)),
    "chain3": ("chain2", (0.76, -1.12, 0.70), (0.78, -1.13, 0.40)),
}
TY = [1.30, 1.75, 2.20, 2.65, 3.10, 3.55, 4.00, 4.45, 4.95]
TZ = [1.00, 0.87, 0.70, 0.53, 0.39, 0.28, 0.20, 0.14, 0.08]
TR = [0.38, 0.325, 0.270, 0.222, 0.180, 0.145, 0.108, 0.072, 0.022]
TAIL = [f"tail{i + 1}" for i in range(8)]
for i in range(8):
    BONES[TAIL[i]] = ("hips" if i == 0 else TAIL[i - 1], (0, TY[i], TZ[i]), (0, TY[i + 1], TZ[i + 1]))
for s, x in ((".L", 1), (".R", -1)):
    BONES["fleg1" + s] = ("chest", (0.50 * x, -0.98, 1.14), (1.10 * x, -0.62, 1.00))
    BONES["fleg2" + s] = ("fleg1" + s, (1.10 * x, -0.62, 1.00), (1.18 * x, -1.08, 0.28))
    BONES["fleg3" + s] = ("fleg2" + s, (1.18 * x, -1.08, 0.28), (1.26 * x, -1.50, 0.0))
    BONES["bleg1" + s] = ("hips", (0.40 * x, 1.05, 1.00), (1.04 * x, 0.72, 1.02))
    BONES["bleg2" + s] = ("bleg1" + s, (1.04 * x, 0.72, 1.02), (1.02 * x, 1.24, 0.32))
    BONES["bleg3" + s] = ("bleg2" + s, (1.02 * x, 1.24, 0.32), (1.15 * x, 0.84, 0.0))
H = {n: S.v3(b[1]) for n, b in BONES.items()}
T = {n: S.v3(b[2]) for n, b in BONES.items()}


# ---------------------------------------------------------------- ตัวช่วยเฉพาะไฟล์
def hs(prim):
    """ย้ายรูปทรงจากพิกัดหัวต้นแบบไปพิกัดจริง"""
    return S.Prim(lambda P, f=prim.fn: f((P - HW) / HK + HO) * HK, HP(prim.lo), HP(prim.hi))


def hc(ch):
    ch.v = HP(ch.v)
    return ch


class Surf:
    """ผิวเมชจริงหลังลดโพลีกอน ใช้วางของแนบผิว (เร็วกว่าไต่ SDF มาก)"""

    def __init__(self, ch):
        from mathutils.bvhtree import BVHTree
        self.t = BVHTree.FromPolygons([tuple(map(float, v)) for v in ch.v], [tuple(int(i) for i in f) for f in ch.f])
        self.N = ch.n
        self.v, self.f = ch.v, ch.f

    def near(self, p):
        """จุดบนผิวที่ใกล้ที่สุด + ทิศตั้งฉาก (เกลี่ยจากมุมโพลีกอน)"""
        q, _, i, _ = self.t.find_nearest(tuple(map(float, p)))
        f = list(self.f[i])
        q = S.v3(q)
        w = 1.0 / (np.linalg.norm(self.v[f] - q, axis=1) + 1e-3)
        return q, S.norm((self.N[f] * w[:, None]).sum(0))

    def drop(self, p, d=(0, 0, -1)):
        """ยิงลงมาหาผิวตามทิศ d"""
        q, _, i, _ = self.t.ray_cast(tuple(map(float, p)), tuple(map(float, S.norm(d))))
        return (None, None) if q is None else self.near(q)


def snap(sf, p, n=0):
    if np.ndim(p[0]) == 0:
        return sf.near(p)
    r = [sf.near(q) for q in p]
    return S.v3([a for a, _ in r]), S.v3([b for _, b in r])


def sculpt_chunk(m, sc, tris, tint=None, field=True, slots=None):
    """เหมือน m.sculpt แต่ปรับสีจุด tint(V, N) และเลือกช่องสีต่อหน้า slots(กึ่งกลางหน้า, ทิศหน้า) ได้"""
    ch = M._decimate(sc.mesh(), tris, sc)
    if tint is not None:
        c = np.asarray(tint(ch.v, ch.n), np.float32)
        ch.c = ch.c * (c[:, None] if c.ndim == 1 else c)
    seen, keep = set(), []
    for f in ch.f:
        k = frozenset(int(i) for i in f)
        if len(k) == len(f) and k not in seen:
            seen.add(k)
            keep.append(f)
    ch.f = keep
    if slots is not None:
        C = np.array([ch.v[list(f)].mean(0) for f in ch.f])
        N = np.array([ch.n[list(f)].mean(0) for f in ch.f])
        ch.fslot = [int(s) for s in slots(C, N)]
    m.chunks.append(ch)
    if field:
        m.field.append(sc)
    return ch


def frame(n, along=(0, 1, 0)):
    """กรอบวางของบนผิว: z = ตั้งฉากผิว, y = แนว along"""
    z = S.norm(n)
    y = S.v3(along) - z * float(S.v3(along) @ z)
    y = S.norm(y)
    return np.stack([np.cross(y, z), y, z], 1)


def keel(w, l, h, slot=KEEL):
    """เกล็ดสันแหลมลู่หลัง (6 สามเหลี่ยม) ฐานจมผิวเล็กน้อย"""
    b = -0.03
    V = [(0, -l * 0.5, b), (w * 0.5, 0, b), (0, l * 0.5, b), (-w * 0.5, 0, b), (0, -l * 0.12, h * 0.62), (0, l * 0.46, h)]
    F = [(0, 1, 4), (0, 4, 3), (1, 5, 4), (1, 2, 5), (3, 4, 5), (3, 5, 2)]
    return S.Chunk(V, F, slot, None, 20)


def ribbon(sc, pts, w, slot, off, sub=1, wd=None):
    """รอยแยกแนบผิว: แถบบางตามเส้นหักมุม กว้างกลางแหลมปลาย"""
    P = S.v3(pts)
    if sub > 1:
        P = np.concatenate([[P[i] + (P[i + 1] - P[i]) * k / sub for k in range(sub)] for i in range(len(P) - 1)] + [[P[-1]]]).astype(np.float32)
    P, N = snap(sc, P)
    n = len(P)
    Tn = S.norm(np.gradient(P, axis=0))
    sd = S.norm(np.cross(N, Tn))
    t = np.linspace(0, 1, n)
    if wd is None:
        wd = w * np.clip(np.sin(np.pi * np.clip(t * 0.92 + 0.04, 0, 1)), 0.10, 1) * (1 + 0.35 * np.sin(np.arange(n) * 2.4))
    wd = np.asarray(wd, np.float32)
    L, _ = snap(sc, P + sd * wd[:, None] / 2, 6)
    R, _ = snap(sc, P - sd * wd[:, None] / 2, 6)
    V = np.concatenate([L + N * off, R + N * off])
    F = [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)]
    ch = S.Chunk(V, F, slot, np.concatenate([N, N]), 60)
    a = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
    if float(a @ N[0]) < 0:
        ch.f = [tuple(reversed(f)) for f in F]
    return ch


def link(p, d, up, R=0.055, L=0.030, r=0.016, slot=RUSTG):
    """ห่วงโซ่ 1 ห่วง (36 สามเหลี่ยม) ยาวตาม d ระนาบห่วงตั้งฉากกับ up"""
    B = frame(up, d)
    V, F, n, k = [], [], 6, 3
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        o = S.v3((c * R * 0.72, s * R + (L if s > 0 else -L), 0))
        for q in range(k):
            b = 2 * math.pi * q / k + 0.5
            V.append(o + S.v3((c * math.cos(b) * r, s * math.cos(b) * r, math.sin(b) * r)))
    for i in range(n):
        for q in range(k):
            j, w = (i + 1) % n, (q + 1) % k
            F.append((i * k + q, j * k + q, j * k + w, i * k + w))
    ch = S.Chunk(V, F, slot, None, 70)
    if (S._vnormals(ch.v, ch.f) * (ch.v - np.repeat([S.v3((math.cos(2 * math.pi * (i + 0.5) / n) * R * 0.72, math.sin(2 * math.pi * (i + 0.5) / n) * R + (L if math.sin(2 * math.pi * (i + 0.5) / n) > 0 else -L), 0)) for i in range(n)], k, 0))).sum() < 0:
        ch.f = [tuple(reversed(f)) for f in F]
    return ch.xform(B, S.v3(p))


def two_sided(V, F, slot, c=None, angle=40, fslot=None):
    """แผ่นบางเห็นสองด้าน (ผ้า สังกะสี)"""
    V = S.v3(V)
    n = len(V)
    ch = S.Chunk(np.concatenate([V, V]), list(F) + [tuple(reversed([i + n for i in f])) for f in F], slot, None, angle, fslot=None if fslot is None else list(fslot) * 2)
    if c is not None:
        c = np.asarray(c, np.float32)
        c = c[:, None] * np.ones((1, 3), np.float32) if c.ndim == 1 else c
        ch.c = np.concatenate([c, c * 0.8])
    return ch


class Model(M.Model):
    """รวมชิ้นย่อยชนิดเดียวกันก่อนคิดเงาอม/น้ำหนักกระดูก (เร็วขึ้นหลายเท่าเมื่อมีชิ้นเล็กหลายร้อยชิ้น)"""

    def build(self, rig=None, **kw):
        g = {}
        for ch in self.chunks:
            g.setdefault((ch.angle if ch.n is None else -1, ch.w is None), []).append(ch)
        self.chunks = []
        for (_, auto), cs in g.items():
            off, F, fs = 0, [], []
            total = sum(len(c.v) for c in cs)
            W = None if auto else {}
            for c in cs:
                F += [tuple(int(i) + off for i in f) for f in c.f]
                fs += list(c.fslot) if c.fslot else [c.slot] * len(c.f)
                for b, a in (c.w or {}).items():
                    W.setdefault(b, np.zeros(total, np.float32))[off:off + len(c.v)] = a
                off += len(c.v)
            self.chunks.append(S.Chunk(np.concatenate([c.v for c in cs]), F, 0, None if cs[0].n is None else np.concatenate([c.n for c in cs]), cs[0].angle, np.concatenate([c.c for c in cs]), W, fs))
        return super().build(rig, **kw)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = Model(NAME, PAL, ao=0.62, ao_scale=2.6)
    body, head, jaw = anatomy(m)
    details(m, body, head, jaw)
    stall(m, body)
    ob = m.build(rig)
    if ob.data.validate(verbose=True):
        print("เมชมีหน้าเสีย")
    animate(rig, ob)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=2.3, radius=1.3, eye=1.55, length=8.4, walkSpeed=2.95, boss=True, attacks=dict(                      # 1.6 / (0.56 x 0.967)
        bite=dict(dur=1.57, hit=[0.90], shape="arc", range=4.2, arc=80, lunge=0.6),
        claw=dict(dur=1.70, hit=[0.96], shape="arc", range=3.6, arc=170),
        tailspin=dict(dur=2.10, hit=[1.10], shape="circle", range=6),
        charge=dict(dur=2.60, hit=[1.00], shape="charge", range=14, width=2.4, time=0.80),
        spit=dict(dur=2.10, hit=[0.90, 1.17, 1.43], shape="projectile", speed=13, count=1, spread=10, range=18, radius=1.6),
        roar=dict(dur=1.70, hit=[0.60], shape="summon", what="ratman", count=4))))
    print(NAME, "tris", ob["tris"], "กระดูก", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


class Boss(A.Beast):
    """Beast + ช่อง s_<กระดูก> (ขยาย: ถุงคอพอง หลอดนีออนดับ/ติด) และ t_<กระดูก> (เลื่อน: ลิ้นแลบ)"""

    def __init__(self, rig, sq=(), mv=(), **kw):
        super().__init__(rig, **kw)
        self.sq, self.mv = sq, mv
        for n in sq:
            self.base["s_" + n] = (1, 1, 1)
        for n in mv:
            self.base["t_" + n] = (0, 0, 0)

    # ---- พื้น: หัวไม่จม หาง/โซ่ทอดราบไปกับพื้น อุ้งเท้าหมุนรอบปลายเล็บ   (ช่อง floor 1 = เปิด 0 = ปิด ใช้ตอนโผล่จากพื้น)
    CLAW_LEN = dict(FL=0.68, FR=0.68, BL=0.53, BR=0.53)

    def touch(self, ob):
        """เก็บจุดเสี่ยงของหัว/ขากรรไกรจากเมชจริง"""
        v = np.array([q.co for q in ob.data.vertices], float)
        g = [ob.vertex_groups[max(q.groups, key=lambda e: e.weight).group].name for q in ob.data.vertices]
        self.pts = {}
        for n in ("head", "jaw"):
            w = v[[i for i, x in enumerate(g) if x == n]]
            ds = [(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)) for a in np.linspace(0, 2 * math.pi, 14, False) for e in (-0.2, -0.9, -1.4)]
            self.pts[n] = w[sorted({int(np.argmax(w @ np.array(d))) for d in ds})]
        self.base["floor"] = (1,)

    def world(self, out, loc):
        rg, D, P = self.rig, {}, {}
        for n in self.order:
            p, R0 = self.parent[n], rg.rest[n]
            up = D[p] if p else np.eye(3)
            D[n] = up @ R0 @ out[n] @ R0.T
            off = R0 @ loc[n] if n in loc else 0
            P[n] = rg.head(n) + off if p is None else P[p] + up @ (rg.head(n) - rg.head(p) + off)
        return D, P

    def low(self, D, P):
        return min(float((P[n][2] + (q - self.rig.head(n)) @ D[n].T[:, 2]).min()) for n, q in self.pts.items())

    def solve(self, c, fk=None):
        k = float(np.asarray(c.get("floor", (1,))).reshape(-1)[0])
        if k < 0.02 or not hasattr(self, "pts"):
            return super().solve(c, fk)
        c = dict(c)
        for leg, L in self.CLAW_LEN.items():
            v = list(c[leg])
            v[2] = max(v[2], k * L * math.sin(math.radians(max(0.0, min(90.0, v[3])))))
            c[leg] = tuple(v)
        n0, h0 = np.asarray(c["neck"], float), np.asarray(c["head"], float)
        out, loc = super().solve(c, fk)
        D, P = self.world(out, loc)
        z = self.low(D, P)
        if z < 0.03:                                                         # ยกคอขึ้นเท่าที่จำเป็น หัวยังชี้ทิศเดิมเป็นส่วนใหญ่
            a, b = 0.0, 70.0
            for _ in range(7):
                m = (a + b) / 2
                c["neck"], c["head"] = tuple(n0 - (0, m * k, 0)), tuple(h0 + (0, m * k * 0.72, 0))
                out, loc = super().solve(c, fk)
                D, P = self.world(out, loc)
                a, b = (m, b) if self.low(D, P) < 0.03 else (a, m)
        rg = self.rig
        for chain, rad in ((self.tail, TR[1:]), (("chain1", "chain2", "chain3"), (0.05, 0.05, 0.05))):
            for n, r in zip(chain, rad):
                p, R0 = self.parent[n], rg.rest[n]
                P[n] = P[p] + D[p] @ (rg.head(n) - rg.head(p))
                v = D[n] @ (rg.tail(n) - rg.head(n))                         # ทิศตามท่าเดิมในโลก แก้เฉพาะเมื่อปลายจะจมพื้น
                L = float(np.linalg.norm(v))
                need = min(0.97 * L, r * 0.96 - P[n][2])
                if v[2] < need:
                    h = v[:2] / max(1e-6, float(np.linalg.norm(v[:2]))) if np.linalg.norm(v[:2]) > 0.02 else np.array([0.3, 0.95])
                    u = np.array([*(h * math.sqrt(max(0.0, L * L - need * need))), need])
                    ax = np.cross(v, u)
                    sn = float(np.linalg.norm(ax))
                    if sn > 1e-8:
                        ang = math.degrees(math.atan2(sn, float(v @ u))) * k
                        D[n] = A._R(tuple(ax / sn), ang) @ D[n]
                out[n] = R0.T @ D[p].T @ D[n] @ R0
        return out, loc

    def bake(self, name, frames):
        act = super().bake(name, frames)
        cb = act.layers[0].strips[0].channelbag(act.slots[0])
        for kind, names in (("scale", self.sq), ("location", self.mv)):
            for n in names:
                if kind == "scale":
                    a = np.maximum(np.array([c.get("s_" + n, (1, 1, 1)) for c, _ in frames], np.float32), 1e-3)
                else:
                    a = np.array([self.rig.rest[n].T @ A._rfu(c.get("t_" + n, (0, 0, 0))) for c, _ in frames], np.float32)
                if np.abs(a - (1 if kind == "scale" else 0)).max() < 1e-4:
                    continue
                for i in range(3):
                    fc = cb.fcurves.new(f'pose.bones["{n}"].{kind}', index=i)
                    fc.keyframe_points.add(len(a))
                    fc.keyframe_points.foreach_set("co", np.stack([np.arange(len(a), dtype=np.float32), a[:, i]], 1).reshape(-1))
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
                    fc.update()
        return act


def animate(rig, ob):
    r = Boss(rig, sq=("throat", "neon"), mv=("tongue1",), spine=["hips", "spine1", "spine2", "chest"],
             legs={"FL": ("fleg1.L", "fleg2.L", "fleg3.L"), "FR": ("fleg1.R", "fleg2.R", "fleg3.R"), "BL": ("bleg1.L", "bleg2.L", "bleg3.L"), "BR": ("bleg1.R", "bleg2.R", "bleg3.R")},
             neck=["neck1", "neck2", "head"], jaw="jaw", tail=TAIL)
    r.touch(ob)
    K, sin, cos, pi = A.K, math.sin, math.cos, math.pi
    ON, OFF = (1, 1, 1), (0.001, 0.001, 0.001)

    def rig_junk(t, k=1.0, amp=1.0):
        """ของบนหลังสั่นตามแรง: t = วินาที, k = ความถี่"""
        w = 2 * pi * t * k
        return {"@umb1": (2.0 * amp * sin(w), 2.2 * amp * cos(w - 0.6), 1.6 * amp * sin(w - 1.1)), "@umb2": (0, 3.0 * amp * sin(w - 1.3), 2.6 * amp * cos(w - 1.5)), "@sign": (0, 1.4 * amp * sin(w - 0.9), 2.4 * amp * cos(w - 0.4)),
                "@tarp1": (0, 2 * amp * sin(w), 0), "@tarp2": (2 * amp * sin(w - 0.8), 4 * amp * sin(w - 0.9), 0), "@tarp3": (4 * amp * sin(w - 1.6), 7 * amp * sin(w - 1.8), 0),
                "@chain1": (0, 5 * amp * sin(w - 0.5), 4 * amp * cos(w)), "@chain2": (0, 7 * amp * sin(w - 1.1), 6 * amp * cos(w - 0.7)), "@chain3": (0, 9 * amp * sin(w - 1.7), 8 * amp * cos(w - 1.3))}

    def flicker(t, bad=0.0):
        """นีออนกะพริบ: ติดเป็นหลัก ดับสั้น ๆ เป็นจังหวะไม่สม่ำเสมอ"""
        return OFF if any(a <= t % 2.4 < b for a, b in ((0.70, 0.76), (0.83, 0.86), (1.93, 1.97))) or (bad and sin(t * 61) * sin(t * 23 + 1) > 1 - bad) else ON

    # ท่าเตรียม: ตัวต่ำ ไหล่สูง คอยื่นต่ำ จ้อง
    B = dict(root=(0, 0, 0), rrot=(0, 0, 0), body=(0, 0, -0.10), brot=(0, 0, 0), chest=(0, 4, 0), neck=(0, 12, 0), head=(0, -12, 0), jaw=(5,), tail=(0, 0), wave=(0, 0, 0),
             FL=(0, 0, 0, 0), FR=(0, 0, 0, 0), BL=(0, 0, 0, 0), BR=(0, 0, 0, 0), s_throat=(1, 1, 1), t_tongue1=(0, 0, 0))

    def idle(p):
        a = 2 * pi * p
        s, c = sin(a), cos(a)
        lick = max(0.0, sin(pi * min(max((p - 0.52) / 0.09, 0), 1))) + max(0.0, sin(pi * min(max((p - 0.63) / 0.09, 0), 1)))
        fk = rig_junk(p, 1.0, 0.8)
        fk["@tongue2"] = (18 * sin(p * 80) * lick, -16 * lick, 0)
        th = 1 + 0.07 * s + 0.05 * sin(2 * a)
        return dict(B, body=(0.05 * c, 0, -0.11 + 0.022 * s), brot=(1.5 * c, 0, 1.0 * s), chest=(-2 * c, 4 - 1.8 * s, 1.5 * c), neck=(9 * c, 12 + 2.5 * s, 3 * c), head=(7 * cos(a - 0.7), -12 - 2 * s, 4 * cos(a - 0.4)),
                    jaw=(5 + 3 * sin(a - 0.6) + 5 * min(lick, 1),), wave=(7, 1.6, p), s_throat=(th, 1 + 0.05 * s, th), t_tongue1=(0, 0.52 * lick, -0.03 * lick), s_neon=flicker(p * 2.4), fk=fk)
    r.func("idle", 2.4, idle)

    def move(p):                                                             # เลื้อยแบบตะกวด: ขาทแยงคู่ ลำตัวบิดสวนกัน หัวนิ่งจ้องเหยื่อ
        a = 2 * pi * p
        s, c = sin(a), cos(a)
        d = dict(B)
        for k, ph in (("FL", 0.0), ("BR", 0.05), ("FR", 0.5), ("BL", 0.55)):
            st = A.step((p + ph) % 1, 1.60, 0.34 if k[0] == "F" else 0.28, 0.56, 30)
            d[k] = (0, st[1] + (0.05 if k[0] == "F" else -0.05), st[2], st[3])
        d.update(body=(0.07 * s, 0.03 * sin(2 * a), -0.13 + 0.045 * sin(2 * a + 0.7)), brot=(10 * c, 1.5 * sin(2 * a), 4 * s), chest=(-21 * c, 4 + 2 * sin(2 * a + 1), -6 * s), neck=(8 * cos(a - 0.25), 14 - 2 * sin(2 * a), 3 * s), head=(5 * cos(a - 0.4), -13 + 2 * sin(2 * a - 0.4), 0),
                 jaw=(9 + 4 * sin(2 * a),), tail=(-8 * c, 1), wave=(13, 1.8, p + 0.30), s_throat=(1 + 0.08 * sin(2 * a), 1, 1 + 0.08 * sin(2 * a)), s_neon=flicker(p * 0.967 + 1.2), fk=rig_junk(p, 2.0, 1.5))
        return d
    r.func("move", 0.967, move)

    def clip(name, keys, junk=(), bad=0.0, shake=(), dead=None):
        """คีย์เฟรม + ของบนหลังสะเทือนหลังจังหวะกระแทก junk=[(วินาที, แรง)]  shake=[(เริ่ม, จบ, แรง)] สั่นถี่ช่วงง้าง/คำราม"""
        dur = keys[-1][0]

        def over(p, c):
            t = p * dur
            fk = rig_junk(t, 1.0, 0.6 * min(1, min(p, 1 - p) * 8) if dead is None else 0.0)
            for t0, amp in junk:
                if t > t0:
                    e = amp * math.exp(-(t - t0) * 5.0)
                    w = (t - t0) * 24
                    for n, v in (("@umb1", (3 * sin(w), 9 * sin(w), 4 * cos(w))), ("@umb2", (0, 12 * sin(w - 0.7), 6 * sin(w))), ("@sign", (0, 7 * sin(w - 0.4), 9 * sin(w - 0.2))), ("@tarp2", (0, 16 * sin(w * 0.6), 0)), ("@tarp3", (0, 24 * sin(w * 0.6 - 0.8), 0)),
                                 ("@chain1", (0, 22 * sin(w * 0.5), 10 * sin(w * 0.5))), ("@chain2", (0, 26 * sin(w * 0.5 - 0.7), 0)), ("@chain3", (0, 30 * sin(w * 0.5 - 1.4), 0))):
                        fk[n] = tuple(x + y * e for x, y in zip(fk.get(n, (0, 0, 0)), v))
            for t0, t1, amp in shake:
                if t0 < t < t1:
                    e = amp * min(1, (t - t0) * 12, (t1 - t) * 12)
                    c["neck"] = tuple(np.asarray(c["neck"], float) + (e * sin(t * 97), e * 0.7 * sin(t * 121), 0))
                    c["head"] = tuple(np.asarray(c["head"], float) + (0, e * sin(t * 143 + 1), e * sin(t * 109)))
                    c["jaw"] = (float(np.asarray(c["jaw"]).reshape(-1)[0]) + e * 1.6 * sin(t * 131),)
            off = dead is not None and t > dead and not (dead + 0.10 < t < dead + 0.16)
            c["s_neon"] = OFF if off else flicker(t + 1.0, bad)
            c["fk"] = fk
            return c
        return r.clip(name, keys, over=over)

    # งับ: ถอยคอเป็นรูปตัวเอสเอียงซ้าย อ้าค้างให้เห็น -> พุ่งฉกงับ -> สะบัดฉีกสองที
    coil = dict(body=(0.06, -0.34, 0.0), brot=(4, -4, 0), chest=(8, -10, 4), neck=(26, -34, 8), head=(-34, 30, -6), jaw=(30,), tail=(-10, 5), s_throat=(1.12, 1.05, 1.12))
    clip("bite", [
        K(0, base=B), K(0.52, "out", base=dict(B, **coil)),
        K(0.78, "lin", body=(0.06, -0.40, -0.02), neck=(28, -38, 9), head=(-36, 32, -6), jaw=(38,)),
        K(0.86, "in", body=(0, 0.30, -0.06), brot=(0, 1, 0), chest=(0, 1, 0), neck=(-2, -4, 0), head=(2, -24, 0), jaw=(52,), FR=(0, 0.40, 0.14, 24), tail=(6, -4), s_throat=(1, 1, 1)),
        K(0.91, "in", body=(0, 0.52, -0.12), chest=(-2, 5, 0), neck=(-6, 7, 0), head=(4, -4, 0), jaw=(-3,), FR=(0, 0.50, 0.0, 0)),
        K(1.03, "out", neck=(18, 2, -10), head=(22, 2, 24), jaw=(0,), chest=(8, 3, 0)),
        K(1.16, "io", neck=(-16, 0, 8), head=(-20, 4, -22), chest=(-6, 3, 0), body=(0, 0.42, -0.10)),
        K(1.36, "io", body=(0, 0.14, -0.10), chest=(0, 4, 0), neck=(2, 10, 0), head=(0, -10, 0), jaw=(10,), FR=(0, 0.22, 0.16, 20)),
        K(1.57, "io", base=B)], junk=[(0.90, 1.0)], shake=[(0.55, 0.80, 1.0)])
    # ตะปบกวาดกว้าง: บิดตัวเปิดขวา ยกกรงเล็บสูง -> กวาดผ่านหน้า -> ตัวหมุนตามแรง
    clip("claw", [
        K(0, base=B),
        K(0.22, "io", body=(0.10, -0.06, -0.20), brot=(-3, 2, 4), chest=(-6, 6, 4), neck=(4, 14, 0), FR=(0.05, 0, 0, 0)),
        K(0.60, "out3", body=(-0.24, -0.16, 0.12), brot=(-6, -9, -9), chest=(-20, -18, -12), neck=(22, -2, 4), head=(12, 6, 4), jaw=(20,), FR=(0.42, 0.34, 1.62, -66), FL=(-0.04, 0.12, 0, 0), tail=(14, 6)),
        K(0.86, "lin", body=(-0.26, -0.20, 0.15), chest=(-24, -20, -14), FR=(0.52, 0.26, 1.78, -74), jaw=(26,)),
        K(0.94, "in", body=(-0.06, 0.12, 0.04), brot=(2, -1, 2), chest=(2, -4, 2), neck=(4, -8, 0), head=(2, -2, 0), jaw=(36,), FR=(0.10, 1.02, 0.86, -18)),
        K(1.00, "lin", body=(0.02, 0.24, -0.06), brot=(9, 3, 8), chest=(20, 4, 11), neck=(-8, -10, -4), head=(-8, -2, 0), FR=(-0.86, 0.92, 0.22, 10), tail=(-18, 2)),
        K(1.12, "out3", body=(0.04, 0.20, -0.12), brot=(13, 4, 9), chest=(32, 6, 13), neck=(-20, -2, -4), head=(-12, -4, 0), FR=(-1.52, 0.42, 0.02, 6), jaw=(16,), tail=(-26, 0)),
        K(1.26, "lin", brot=(12, 3, 8), chest=(30, 6, 12)),
        K(1.48, "io", body=(-0.02, 0.04, -0.10), brot=(4, 1, 2), chest=(8, 5, 2), neck=(-4, 10, 0), head=(-4, -12, 0), FR=(-0.60, 0.22, 0.36, 26), jaw=(8,)),
        K(1.70, "io", base=B)], junk=[(0.98, 1.1)], shake=[(0.60, 0.88, 0.7)])
    # ฟาดหางรอบตัว: ขดบิดขวา หางม้วนรวบ -> หมุนซ้ายเต็มวง หางเหยียดตึงกวาดลานพร้อมฝาท่อเหล็ก -> ไถลเบรก
    clip("tailspin", [
        K(0, base=B),
        K(0.60, "out", rrot=(-34, 0, 0), body=(0, 0, -0.26), chest=(-26, 4, -6), neck=(-34, 4, 0), head=(-18, -6, 0), jaw=(14,), tail=(-96, 6), FL=(0.05, 0.10, 0, 0), BR=(0.10, 0.05, 0, 0)),
        K(0.92, "lin", rrot=(-42, 0, 0), body=(0, 0, -0.30), chest=(-30, 4, -7), neck=(-38, 4, 0), tail=(-112, 8)),
        K(1.04, "in", rrot=(60, 0, 0), body=(0, 0, -0.14), brot=(0, 0, -6), chest=(16, 0, 4), neck=(26, 0, 0), head=(14, -8, 0), jaw=(30,), tail=(-46, 16), FL=(0.10, 0.10, 0.22, 20), BR=(0.10, 0, 0.18, 20), FR=(0, 0, 0, 0), BL=(0, 0, 0, 0)),
        K(1.18, "lin", rrot=(222, 0, 0), chest=(20, 0, 6), neck=(30, 0, 0), tail=(-30, 14), FL=(0, 0, 0, 0), BR=(0, 0, 0, 0), FR=(-0.10, 0.10, 0.24, 20), BL=(-0.10, 0, 0.18, 20)),
        K(1.34, "out", rrot=(352, 0, 0), brot=(0, 0, 4), chest=(6, 2, 2), neck=(8, 6, 0), tail=(10, 6), FR=(0, 0, 0, 0), BL=(0, 0, 0, 0), jaw=(18,)),
        K(1.52, "out", rrot=(372, 0, 0), body=(0, 0, -0.24), brot=(0, 0, 0), chest=(-10, 6, 0), neck=(-14, 12, 0), head=(-6, -10, 0), tail=(52, 0), jaw=(10,)),
        K(1.80, "io", rrot=(358, 0, 0), body=(0, 0, -0.14), chest=(3, 4, 0), neck=(4, 12, 0), head=(0, -12, 0), tail=(-14, 0)),
        K(2.10, "io", base=dict(B, rrot=(360, 0, 0)))], junk=[(1.04, 0.9), (1.50, 1.0)], shake=[(0.62, 0.94, 0.8)])
    # ไถลท้องพุ่งชน: หมอบถอย ตะกุยพื้น -> ถีบพุ่ง ท้องแนบพื้น ขาลู่หลัง ปากอ้า -> จิกเบรก
    slide = dict(body=(0, 0.30, -0.47), brot=(0, 1, 0), chest=(0, 4, 0), neck=(0, 6, 0), head=(0, -20, 0), jaw=(36,), FL=(0.30, -0.95, 0.12, 62), FR=(-0.30, -0.95, 0.12, 62), BL=(0.26, -0.85, 0.10, 62), BR=(-0.26, -0.85, 0.10, 62), tail=(0, 6))
    clip("charge", [
        K(0, base=B),
        K(0.34, "out", body=(0, -0.30, -0.16), chest=(0, 10, 0), neck=(0, 18, 0), head=(0, -18, 0), jaw=(12,), FL=(0, 0.35, 0.30, 24), tail=(0, 10)),
        K(0.48, "in", FL=(0, -0.42, 0.0, 10), body=(0, -0.34, -0.18), chest=(-6, 12, 0)),
        K(0.72, "io", FL=(0, 0.0, 0, 0), FR=(0, 0.10, 0, 0), body=(0, -0.50, -0.26), brot=(0, 4, 0), chest=(0, 10, 0), neck=(0, 6, 0), head=(0, -14, 0), jaw=(20,), tail=(0, 22)),
        K(0.90, "lin", body=(0, -0.56, -0.30), tail=(0, 26)),
        K(1.00, "in", base=dict(B, **slide)),
        K(1.26, "lin", chest=(7, 4, 0), neck=(-5, 6, 0), tail=(12, 5)), K(1.52, "lin", chest=(-7, 4, 0), neck=(5, 6, 0), tail=(-12, 5)),
        K(1.80, "lin", chest=(0, 4, 0), neck=(0, 6, 0), tail=(0, 6)),
        K(1.94, "out", body=(0, -0.12, -0.10), brot=(0, 6, 0), chest=(0, -10, 0), neck=(0, -10, 0), head=(0, 10, 0), jaw=(8,), FL=(0.20, 0.52, 0.0, 0), FR=(-0.20, 0.46, 0.0, 0), BL=(0.15, -0.10, 0, 0), BR=(-0.15, -0.16, 0, 0), tail=(16, 26)),
        K(2.14, "io", body=(0, 0.16, -0.24), brot=(0, 0, 0), chest=(4, 10, 0), neck=(6, 18, 0), head=(0, -10, 0), tail=(-10, -2)),
        K(2.60, "io", base=B)], junk=[(0.98, 1.2), (1.94, 1.3)], shake=[(0.50, 0.92, 0.7), (1.0, 1.8, 1.2)])
    # พ่นพิษสามก้อน: เงยคอ ถุงคอพองเรือง -> สะบัดถ่มซ้าย ขวา กลาง ถุงแฟบลงทีละจังหวะ
    up = lambda yaw, th, j=8: dict(body=(0, -0.20, 0.02), brot=(0, -3, 0), chest=(0, -12, 0), neck=(yaw, -30, 0), head=(0, 26, 0), jaw=(j,), s_throat=(th, 1 + (th - 1) * 0.55, th))
    out = lambda yaw, th: dict(body=(0, 0.20, -0.06), brot=(0, 1, 0), chest=(yaw * 0.3, 2, 0), neck=(yaw, 4, 0), head=(0, -36, 0), jaw=(50,), s_throat=(th, 1, th))
    clip("spit", [
        K(0, base=B), K(0.50, "out", base=dict(B, **up(8, 1.70, 2))), K(0.81, "lin", **up(10, 2.15, 0)),
        K(0.90, "in", **out(12, 1.55)), K(1.05, "out", **up(-6, 1.80)), K(1.17, "in", **out(-12, 1.30)), K(1.31, "out", **up(0, 1.55)), K(1.43, "in", **out(0, 1.0)),
        K(1.62, "out", body=(0, 0.04, -0.14), chest=(0, 4, 0), neck=(0, 6, 0), head=(0, -10, 0), jaw=(20,), s_throat=(0.92, 0.95, 0.92)),
        K(2.10, "io", base=B)], junk=[(0.90, 0.5), (1.17, 0.5), (1.43, 0.7)], shake=[(0.50, 0.82, 1.2)])
    # คำรามเรียกฝูงหนู: ก้มสูดลม -> ยืดอกเชิดคออ้าสุด สั่นทั้งตัว หางฟาด
    clip("roar", [
        K(0, base=B), K(0.34, "io", body=(0, -0.22, -0.22), chest=(0, 11, 0), neck=(0, 12, 0), head=(0, 6, 0), jaw=(2,), s_throat=(1.2, 1.1, 1.2), tail=(0, -2)),
        K(0.56, "out3", body=(0, 0.06, 0.20), brot=(0, -9, 0), chest=(0, -22, 0), neck=(0, -30, 0), head=(0, 18, 0), jaw=(58,), s_throat=(1.5, 1.2, 1.5), tail=(18, 10), FR=(0, 0.16, 0, 0)),
        K(0.90, "lin", neck=(10, -28, 0), head=(4, 16, 0), tail=(-22, 14), chest=(3, -22, 0)), K(1.24, "lin", neck=(-10, -28, 0), head=(-4, 16, 0), tail=(20, 10), chest=(-3, -21, 0), jaw=(54,)),
        K(1.42, "io", body=(0, 0.08, -0.16), brot=(0, 0, 0), chest=(0, 8, 0), neck=(0, 18, 0), head=(0, -12, 0), jaw=(16,), s_throat=(1.05, 1, 1.05), tail=(0, 0)),
        K(1.70, "io", base=B)], junk=[(0.54, 1.0), (0.80, 0.9), (1.10, 0.9)], bad=0.5, shake=[(0.52, 1.30, 2.4)])
    clip("hit", [
        K(0, base=B), K(0.08, "out", body=(0.06, -0.16, -0.18), brot=(-5, 0, 6), chest=(-10, -4, 6), neck=(-20, -8, 8), head=(-14, -6, 14), jaw=(28,), tail=(10, 4)),
        K(0.20, "io", chest=(4, 6, -2), neck=(8, 14, -3), head=(4, -10, -4), jaw=(10,), body=(0, 0, -0.13), brot=(2, 0, -2)), K(0.40, "io", base=B)], junk=[(0.04, 0.8)])
    # เสียหลัก: หัวสะบัด ขาหน้าพับ ทรุดท้องกระแทกพื้น หอบ แล้วยันตัวลุกทีละข้าง
    down = dict(body=(0.04, 0.06, -0.50), brot=(3, 1, 7), chest=(8, 9, 6), neck=(14, 30, 12), head=(8, 4, 16), jaw=(24,), tail=(0, -3), FL=(0.34, 0.24, 0, 0), FR=(-0.40, 0.05, 0, 0), BL=(0.24, -0.10, 0, 0), BR=(-0.26, 0.16, 0, 0))
    clip("stagger", [
        K(0, base=B), K(0.16, "out", body=(0.08, -0.18, 0.02), brot=(-6, -4, -4), chest=(-12, -14, -6), neck=(-22, -30, -8), head=(-10, -10, -10), jaw=(40,), FR=(0, 0.05, 0.30, 24)),
        K(0.42, "in", base=dict(B, **down)), K(0.54, "out", body=(0.04, 0.04, -0.42), chest=(8, 5, 6), neck=(14, 20, 12), jaw=(14,)), K(0.70, "in", body=(0.04, 0.05, -0.51), chest=(8, 10, 6), neck=(16, 31, 14), head=(8, 3, 20), jaw=(26,)),
        K(1.10, "io", body=(0.04, 0.05, -0.48), neck=(10, 28, 12), head=(4, 4, 16), jaw=(16,), s_throat=(1.12, 1.05, 1.12)), K(1.44, "io", body=(0.04, 0.05, -0.51), neck=(14, 31, 13), jaw=(24,), s_throat=(1, 1, 1)),
        K(1.70, "io", body=(-0.08, -0.04, -0.28), brot=(-3, -3, -7), chest=(-8, -2, -6), neck=(-10, 14, -6), head=(-6, -4, -6), FL=(0.10, 0.06, 0.12, 14), jaw=(10,)),
        K(1.94, "io", body=(0.03, 0, -0.14), brot=(1, 0, 3), chest=(3, 2, 2), neck=(6, 6, 3), head=(6, -8, 8), FL=(0, 0, 0, 0), FR=(-0.08, 0.02, 0.10, 14), BL=(0, 0, 0, 0), BR=(0, 0, 0, 0)),
        K(2.20, "io", base=B)], junk=[(0.14, 0.8), (0.42, 1.6)], bad=0.6)
    # ล้ม: เชิดคอเฮือกสุดท้าย -> ฟาดลงทั้งตัว คอพับข้าง หางนิ่ง ป้ายนีออนดับ
    clip("death", [
        K(0, base=B), K(0.30, "out", body=(0, -0.10, 0.18), brot=(4, -10, -4), chest=(8, -24, -6), neck=(14, -36, -8), head=(6, -8, -8), jaw=(54,), FR=(0.10, 0.10, 0.70, 0), tail=(16, 12), s_throat=(1.4, 1.15, 1.4)),
        K(0.66, "in", base=dict(B, body=(0.10, 0.10, -0.45), brot=(2, 2, 9), chest=(10, 9, 8), neck=(24, 32, 16), head=(16, 0, 30), jaw=(30,), tail=(-26, -4), FL=(0.44, 0.40, 0.02, 0), FR=(-0.52, 0.10, 0.02, 0), BL=(0.34, -0.30, 0.02, 30), BR=(-0.36, 0.10, 0.02, 0))),
        K(0.78, "out", body=(0.10, 0.08, -0.39), chest=(10, 6, 8), neck=(24, 25, 16), jaw=(16,), tail=(-28, 0)),
        K(0.94, "in", body=(0.10, 0.08, -0.455), chest=(10, 9, 8), neck=(25, 33, 17), jaw=(24,), tail=(-30, -4)),
        K(1.30, "io", neck=(26, 34, 18), head=(18, 0, 34), jaw=(20,), s_throat=(0.90, 0.94, 0.90)), K(1.40, "lin", jaw=(20,))], junk=[(0.66, 1.8)], bad=0.7, dead=0.80)
    # เกิด: พุ่งทะลุพื้นท่อขึ้นมาทั้งตัว ปากนำ แล้วกระแทกลงสี่ขา
    clip("spawn", [
        K(0, base=dict(B, floor=(0,), root=(0, -0.60, -3.05), rrot=(0, -40, 0), neck=(0, -10, 0), head=(0, -6, 0), jaw=(8,), FL=(0, 0.30, 0.2, 0), FR=(0, 0.30, 0.2, 0), tail=(0, -20))),
        K(0.40, "out", root=(0, 0.10, -0.55), rrot=(0, -36, 0), neck=(0, -18, 0), head=(0, 8, 0), jaw=(56,), FL=(0.20, 0.55, 0.45, -20), FR=(-0.20, 0.45, 0.55, -20), s_throat=(1.35, 1.1, 1.35)),
        K(0.66, "in", base=dict(B, floor=(1,), body=(0, 0.10, -0.40), chest=(0, 12, 0), neck=(0, 14, 0), head=(0, -10, 0), jaw=(14,), FL=(0.16, 0.10, 0, 0), FR=(-0.16, 0.10, 0, 0), tail=(0, 14))),
        K(0.84, "out", body=(0, 0.02, -0.02), chest=(0, -6, 0), neck=(6, -4, 0), head=(4, -6, 0), jaw=(30,), tail=(10, 4)),
        K(1.20, "io", base=B)], junk=[(0.66, 1.6)], bad=0.4)
    return r


def anatomy(m):
    # ---- ลำตัว คอ หาง ขา: ก้อนเดียวต่อเนื่อง ไหล่สูงกว่าสะโพก คอหนา
    b = S.Sculpt(SKIN, voxel=0.040, adapt=0.15, wsoft=0.10)
    b.add(S.ell((0, -0.76, 1.17), (0.58, 0.62, 0.45)), 0.20, "chest")
    b.add(S.ell((0, -0.72, 1.36), (0.42, 0.50, 0.32)), 0.18, "chest")                                       # หนอกไหล่
    b.add(S.ell((0, 0.10, 1.03), (0.64, 0.92, 0.46)), 0.25, "spine1")
    b.add(S.ell((0, -0.22, 1.08), (0.61, 0.60, 0.44)), 0.20, "spine2")
    b.add(S.ell((0, 1.02, 1.02), (0.47, 0.55, 0.37)), 0.20, "hips")
    b.add(S.ell((0.37, -0.95, 1.32), (0.28, 0.38, 0.26), (0, 22, 0)), 0.14, "chest", mir=True)            # สะบักนูน
    b.add(S.ell((0.30, 1.02, 1.14), (0.24, 0.34, 0.20)), 0.14, "hips", mir=True)
    b.tube([(0, -1.05, 1.22), (0, -1.42, 1.32), (0, -1.78, 1.41), (0, -2.16, 1.50)], [0.44, 0.355, 0.310, 0.300], ["neck1", "neck1", "neck2"], k=0.12, n=8)
    b.add(S.ell((0, -1.84, 1.20), (0.235, 0.36, 0.22), (14, 0, 0)), 0.12, "throat")                          # ถุงใต้คอหย่อน
    b.add(S.ell((0, -1.42, 1.08), (0.25, 0.32, 0.20), (10, 0, 0)), 0.12, "neck1")
    for y, z, r in ((-1.24, 1.25, 0.41), (-1.50, 1.33, 0.345), (-1.76, 1.40, 0.320)):                       # รอยพับหนังคอ
        b.add(S.torus((0, y, z - 0.02), r, 0.036, (74, 0, 0)), 0.045, "neck1" if y > -1.64 else "neck2")
    b.tube(list(zip([0] * 9, TY, TZ)), TR, TAIL, k=0.10, n=20)
    for i in range(3):                                                                                       # หนังย่นข้างท้อง
        b.tube([(0.51, -0.30 + 0.34 * i, 1.30), (0.645, -0.24 + 0.34 * i, 1.04), (0.54, -0.16 + 0.34 * i, 0.76)], [0.03, 0.045, 0.03], "spine2" if i == 0 else "spine1", k=0.05, n=5, mir=True)
    s, e, w = H["fleg1.L"], H["fleg2.L"], H["fleg3.L"]
    b.add(S.cone(s, e, 0.275, 0.175), 0.14, "fleg1.L", mir=True)
    b.add(S.ell((s + e) / 2 + (0.02, 0.05, 0.07), (0.29, 0.20, 0.20), (0, 14, -30)), 0.08, "fleg1.L", mir=True)
    b.add(S.cone(e, e + (w - e) * 0.45, 0.170, 0.205), 0.06, "fleg2.L", mir=True)                            # แขนท่อนล่างล่ำผิดส่วน
    b.add(S.cone(e + (w - e) * 0.35, w, 0.205, 0.130), 0.06, "fleg2.L", mir=True)
    b.add(S.cone(e + (0.02, 0.03, 0.02), e + (0.07, 0.22, 0.06), 0.11, 0.02), 0.05, "fleg1.L", mir=True)      # ศอกแหลม
    s, e, w = H["bleg1.L"], H["bleg2.L"], H["bleg3.L"]
    b.add(S.cone(s, e, 0.275, 0.170), 0.16, "bleg1.L", mir=True)
    b.add(S.ell((s + e) / 2 + (0, 0.08, -0.02), (0.31, 0.23, 0.21), (0, 0, -28)), 0.08, "bleg1.L", mir=True)
    b.add(S.cone(e, e + (w - e) * 0.4, 0.165, 0.165), 0.06, "bleg2.L", mir=True)
    b.add(S.cone(e + (w - e) * 0.35, w, 0.165, 0.105), 0.06, "bleg2.L", mir=True)

    def skin(V, N):                                                          # ลายพาดเหลืองหม่นบนเกล็ดดำ ล่างมืด
        y = V[:, 1] + 0.10 * np.sin(V[:, 2] * 7 + V[:, 0] * 5)
        band = np.clip((np.sin(y * 6.6) - 0.50) * 2.6, 0, 1) * np.clip(1.1 - np.abs(V[:, 0]) * 0.55, 0.2, 1)
        spot = np.clip((np.sin(V[:, 0] * 17 + 2) * np.sin(V[:, 1] * 15) * np.sin(V[:, 2] * 16 + 1) - 0.32) * 4, 0, 1)
        k = np.clip(band * 0.6 + spot * 0.5, 0, 1)[:, None]
        c = S.v3((0.56, 0.52, 0.58)) * (1 - k) + S.v3((1.0, 0.90, 0.72)) * k
        up = np.clip(V[:, 2] / 0.9, 0, 1)
        return c * (0.66 + 0.34 * up)[:, None]

    bs = Surf(sculpt_chunk(m, b, 5000, skin))

    # ---- เท้าและนิ้ว
    f = S.Sculpt(SKIN, voxel=0.026, adapt=0.2, wsoft=0.05)
    toes = []
    for w, t, bn, fan, k in ((H["fleg3.L"], T["fleg3.L"], "fleg3.L", (-64, -32, -5, 22, 54), 1.28), (H["bleg3.L"], T["bleg3.L"], "bleg3.L", (-40, -14, 8, 30, 66), 1.08)):
        c = S.v3((w[0] * 0.4 + t[0] * 0.6, w[1] * 0.45 + t[1] * 0.55, 0.095 * k))
        f.add(S.cone(w, c, 0.115 * k, 0.105 * k), 0.05, bn, mir=True)
        f.add(S.ell(c, (0.155 * k, 0.170 * k, 0.082 * k)), 0.06, bn, mir=True)
        for i, a in enumerate(fan):
            d = S.v3((math.sin(math.radians(a + 12)), -math.cos(math.radians(a + 12)), 0))
            L = (0.24, 0.30, 0.33, 0.30, 0.22)[i] * k
            p1, p2 = c + d * (0.10 * k + L * 0.45) + (0, 0, 0.05), c + d * (0.10 * k + L)
            p2[2] = 0.052 * k
            f.add(S.cone(c + d * 0.08, p1, 0.068 * k, 0.054 * k), 0.03, bn, mir=True)
            f.add(S.cone(p1, p2, 0.052 * k, 0.046 * k), 0.015, bn, mir=True)
            toes.append((p2, d, bn, k))
    sculpt_chunk(m, f, 1400, lambda V, N: S.v3((0.52, 0.48, 0.54)) * (0.75 + 0.5 * np.clip(V[:, 2] / 0.3, 0, 0.5))[:, None])
    for p, d, bn, k in toes:                                                 # กรงเล็บโค้ง
        q = k * 1.25
        m.add(S.pipe([p - d * 0.03 + (0, 0, 0.014), p + d * 0.090 * q + (0, 0, 0.062 * q), p + d * 0.200 * q + (0, 0, -p[2] + 0.004)], (0.044 * k, 0.032 * k, 0.002), CLAW, 5, 4), bone=bn, mir=True)

    # ---- หัวกะโหลกลิ่มแบน สันคิ้วยื่น โหนกจมูก (พิกัดหัวต้นแบบ ผ่าน hs)
    h = S.Sculpt(SKIN, voxel=0.028, adapt=0.12, wsoft=0.05)
    kk = HK
    h.add(hs(S.ell((0, -2.20, 1.40), (0.255, 0.30, 0.185))), 0.08 * kk, "head")
    h.add(hs(S.ell((0.185, -2.20, 1.32), (0.125, 0.22, 0.165))), 0.08 * kk, "head")
    h.add(hs(S.ell((-0.185, -2.20, 1.32), (0.125, 0.22, 0.165))), 0.08 * kk, "head")                         # กล้ามขากรรไกร
    h.add(hs(S.ell((0, -2.62, 1.355), (0.185, 0.46, 0.125), (9, 0, 0))), 0.10 * kk, "head")
    h.add(hs(S.cone((0, -2.60, 1.35), (0, -2.98, 1.285), 0.125, 0.098)), 0.08 * kk, "head")
    h.add(hs(S.ell((0.062, -2.985, 1.335), (0.060, 0.085, 0.052))), 0.04 * kk, "head", mir=True)
    P = S.catmull([(0.220, -2.20, 1.480), (0.205, -2.42, 1.540), (0.140, -2.60, 1.490), (0.085, -2.82, 1.425)], 6)
    R = np.interp(np.linspace(0, 3, 6), range(4), [0.052, 0.068, 0.046, 0.020])
    for i in range(5):                                                                                        # สันคิ้วลากถึงจมูก
        h.add(hs(S.cone(P[i], P[i + 1], float(R[i]), float(R[i + 1]))), 0.03 * kk, "head", mir=True)
    h.cut(hs(S.ell((0.225, -2.455, 1.425), (0.075, 0.110, 0.055), (14, 0, 12))), 0.02, mir=True)              # เบ้าตา
    h.cut(hs(S.ell((0.105, -3.030, 1.345), (0.026, 0.040, 0.018), (30, 0, 0))), 0.012, mir=True)
    P = S.catmull([(0.238, -2.28, 1.262), (0.195, -2.55, 1.252), (0.150, -2.82, 1.225), (0.075, -3.04, 1.205), (0, -3.085, 1.205)], 8)
    for i in range(7):                                                                                        # ริมฝีปากหยัก
        h.add(hs(S.cone(P[i], P[i + 1], 0.034 + 0.006 * (i % 2), 0.034 + 0.006 * ((i + 1) % 2))), 0.025 * kk, "head", mir=True)
    h.cut(hs(S.box((0, -2.78, 1.105), (0.42, 0.50, 0.105), 0.0, (3.8, 0, 0))), 0.012)

    def headskin(V, N):
        q = (V - HW) / HK + HO
        k = np.clip((np.sin(q[:, 1] * 15 + 6 * np.abs(q[:, 0])) - 0.55) * 2, 0, 1)[:, None] * 0.6
        c = S.v3((0.58, 0.54, 0.60)) * (1 - k) + S.v3((1.0, 0.90, 0.72)) * k
        lip = (np.clip(1 - np.abs(q[:, 2] - (1.232 + (q[:, 1] + 2.78) * 0.05)) / 0.040, 0, 1) * (q[:, 1] < -2.30) * (np.abs(q[:, 0]) > 0.03))[:, None]
        c = c * (1 - lip) + S.v3((1.0, 0.92, 0.78)) * lip
        return c * (0.78 + 0.22 * np.clip((q[:, 2] - 1.2) / 0.25, 0, 1))[:, None]

    def headslots(C, N):
        q = (C - HW) / HK + HO
        ln = 1.105 + 0.105 + (q[:, 1] + 2.78) * 0.066
        return np.where((N[:, 2] < -0.6) & (q[:, 1] < -2.29) & (np.abs(q[:, 2] - ln) < 0.03), MOUTH, SKIN)

    hsf = Surf(sculpt_chunk(m, h, 1700, headskin, slots=headslots))
    j = S.Sculpt(SKIN, voxel=0.028, adapt=0.12, wsoft=0.05)
    j.add(hs(S.cone((0.190, -2.18, 1.215), (0.150, -2.60, 1.155), 0.092, 0.068)), 0.04 * kk, "jaw", mir=True)
    j.add(hs(S.cone((0.150, -2.60, 1.155), (0.050, -3.00, 1.130), 0.068, 0.054)), 0.04 * kk, "jaw", mir=True)
    j.add(hs(S.ell((0, -2.62, 1.135), (0.145, 0.42, 0.055))), 0.05 * kk, "jaw")
    j.add(hs(S.ell((0, -2.99, 1.125), (0.080, 0.075, 0.050))), 0.04 * kk, "jaw")
    j.cut(hs(S.box((0, -2.78, 1.300), (0.42, 0.52, 0.105), 0.0, (3.8, 0, 0))), 0.012)
    sculpt_chunk(m, j, 520, lambda V, N: np.tile(S.v3((0.78, 0.72, 0.64)), (len(V), 1)), slots=lambda C, N: np.where((N[:, 2] > 0.6) & (((C - HW) / HK + HO)[:, 1] < -2.24), MOUTH, SKIN))
    return bs, hsf, None


def details(m, b, h, j):
    # ---- ฟันโค้งไม่เท่ากัน โผล่พ้นริมฝีปาก
    U = S.catmull([(0.222, -2.36, 1.246), (0.190, -2.58, 1.240), (0.148, -2.82, 1.216), (0.082, -3.02, 1.196), (0.022, -3.085, 1.192)], 11)
    LU = [0.045, 0.060, 0.050, 0.078, 0.060, 0.100, 0.070, 0.090, 0.060, 0.082, 0.056]
    for sx in (1, -1):
        for i, p in enumerate(U):
            if (sx, i) in ((1, 4), (-1, 7)):                                  # ฟันหัก
                continue
            l = LU[i]
            m.add(hc(S.lathe([(0.0135 + l * 0.07, -0.018), (0.010 + l * 0.04, l * 0.5), (0.0, l)], TOOTH, 5, (p[0] * sx, p[1], p[2]), axis=(0.10 * sx, 0.22, -1))), bone="head")
    D = S.catmull([(0.176, -2.42, 1.190), (0.146, -2.64, 1.188), (0.108, -2.86, 1.176), (0.040, -3.030, 1.168)], 9)
    for sx in (1, -1):
        for i, p in enumerate(D):
            l = (0.045, 0.062, 0.050, 0.080, 0.056, 0.066, 0.052, 0.092, 0.060)[i]
            m.add(hc(S.lathe([(0.0125 + l * 0.06, -0.018), (0.0, l)], TOOTH, 5, (p[0] * sx, p[1], p[2]), axis=(0.16 * sx, 0.10, 1))), bone="jaw")
    # ลิ้นสองแฉก (หดอยู่ในปาก เลื่อนออกได้)
    o = [(-0.030, 0.0), (0.030, 0.0), (0.024, -0.34), (0.055, -0.56), (0.012, -0.42), (0.0, -0.36), (-0.012, -0.42), (-0.055, -0.56), (-0.024, -0.34)]
    tg = hc(S.slab(o, 0.016, RED, "xy", 0, (0, -2.36, 1.205)))
    t = np.clip((HP((0, -2.55, 0))[1] - tg.v[:, 1]) / 0.2, 0, 1).astype(np.float32)
    tg.w = {"tongue1": 1 - t, "tongue2": t}
    m.chunks.append(tg)
    # ---- ตาขวาดี: เลนส์เรืองรูม่านตาผ่า ใต้คิ้วหนา
    c, n = snap(h, HP((-0.200, -2.455, 1.430)))
    R = frame(S.v3((-0.80, -0.42, 0.44)), (0, 1, 0.1))
    V = [(math.cos(2 * math.pi * i / 9) * 0.125, math.sin(2 * math.pi * i / 9) * 0.110, -0.02) for i in range(9)] + [(math.cos(2 * math.pi * i / 9) * 0.088, math.sin(2 * math.pi * i / 9) * 0.074, 0.030) for i in range(9)] + [(0, 0, 0.048)]
    F = [(i, (i + 1) % 9, 9 + (i + 1) % 9, 9 + i) for i in range(9)] + [(9 + i, 9 + (i + 1) % 9, 18) for i in range(9)]
    m.add(S.Chunk(V, F, GLOW, None, 60, fslot=[DARK] * 9 + [GLOW] * 9).xform(R, c + S.v3((-0.045, -0.02, 0.035))), bone="head")
    m.add(S.slab([(-0.015, 0), (0, -0.072), (0.015, 0), (0, 0.072)], 0.012, DARK, "xy", 0, (0, 0, 0.050)).xform(R @ S.rot_xyz((0, 0, 78)), c + S.v3((-0.045, -0.02, 0.035))), bone="head")
    # ---- ตาซ้ายบอด: เบ้าเรืองขุ่นไร้รูม่านตา รอยฟันเส้นเดียวพาดจากหน้าผากเฉียงลงถึงริมฝีปาก ขอบแผลเป็นเกล็ดแตก
    c, n = snap(h, HP((0.200, -2.455, 1.430)))
    R = frame(S.v3((0.90, -0.40, 0.16)), (0, 1, 0.1))
    V = [(math.cos(2 * math.pi * i / 7) * 0.085, math.sin(2 * math.pi * i / 7) * 0.050, -0.01) for i in range(7)] + [(0, 0, 0.022)]
    m.add(S.Chunk(V, [(i, (i + 1) % 7, 7) for i in range(7)], GLOW, None, 60).xform(R, c + S.v3((0.012, 0, 0))), bone="head")
    scar = [HP(q) for q in ((0.060, -2.17, 1.600), (0.118, -2.27, 1.605), (0.165, -2.36, 1.590), (0.215, -2.42, 1.525), (0.225, -2.465, 1.430), (0.230, -2.515, 1.360), (0.215, -2.560, 1.300), (0.205, -2.590, 1.262))]
    m.add(ribbon(h, scar, 0, DARK, 0.005, wd=[0.02, 0.085, 0.115, 0.13, 0.15, 0.13, 0.10, 0.05]), bone="head")
    m.add(ribbon(h, scar, 0, GLOW, 0.014, wd=[0.004, 0.028, 0.044, 0.050, 0.060, 0.052, 0.036, 0.010]), bone="head")
    for q in (((0.158, -2.35, 1.592), (0.100, -2.40, 1.570), (0.070, -2.47, 1.535)), ((0.230, -2.525, 1.350), (0.245, -2.44, 1.315), (0.250, -2.38, 1.300))):
        m.add(ribbon(h, [HP(u) for u in q], 0, GLOW, 0.012, wd=[0.026, 0.016, 0.004]), bone="head")
    # ---- ลำคอปริเรือง: หนังแตกเป็นแผ่นเหมือนโคลนแห้ง แสงพิษลอดตามร่อง กว้างใต้คอ แคบลงเมื่อไต่ขึ้นหลัง
    rng = np.random.RandomState(11)
    def neck(a, y):                                                          # (มุมรอบคอ 0 = ใต้คอ, ระยะตามคอ) -> จุดใกล้ผิว
        t = (y + 1.05) / -1.05
        r, z = 0.46 - 0.13 * t, 1.20 + 0.22 * t
        a = math.radians(a)
        return S.v3((math.sin(a) * r, y, z - math.cos(a) * r))
    da, dy = 38.0, 0.215
    node = {}
    for r in range(-1, 11):                                                  # ตาข่ายหกเหลี่ยมสั่นตำแหน่ง
        for q in range(-8, 9):
            a = q * da * 0.5
            y = -1.10 - r * dy * 0.5 - (dy * 0.16 if (q + r) % 2 else -dy * 0.16)
            node[(q, r)] = (a + rng.uniform(-8, 8), y + rng.uniform(-0.035, 0.035))
    edges = []
    for (q, r), v in node.items():
        if (q + r) % 2 == 0:
            for o in ((q + 1, r), (q - 1, r), (q, r - 1)):
                if o in node:
                    edges.append((v, node[o]))
    for (a0, y0), (a1, y1) in edges:
        am, ym = abs(a0 + a1) / 2, (y0 + y1) / 2
        if not (-2.02 < ym < -1.12) or am > 128 or rng.rand() < 0.10 + 0.55 * max(0, (am - 60) / 70):
            continue
        k = (1.05 - 0.75 * am / 128) * (0.75 + 0.5 * rng.rand())
        P = [neck(a0, y0), neck((a0 + a1) / 2 + rng.uniform(-4, 4), ym + rng.uniform(-0.02, 0.02)), neck(a1, y1)]
        if am < 100:
            m.add(ribbon(b, P, 0, DARK, 0.006, wd=[0.095 * k, 0.075 * k, 0.095 * k]), auto=True)
        m.add(ribbon(b, P, 0, GLOW, 0.015, wd=[0.050 * k, 0.026 * k, 0.050 * k]), auto=True)
    # ---- เกล็ดสัน: สองแถวบนคอ-หลัง กลายเป็นครีบใบมีดบนหาง
    def row(xs, ys, w, l, hg, sc=b, slot=KEEL):
        for i, y in enumerate(ys):
            f = i / max(1, len(ys) - 1)
            g = lambda v: v[0] + (v[1] - v[0]) * f if hasattr(v, "__len__") else v
            for x in xs:
                P0, nn = sc.drop((x, y, 2.6))
                if P0 is not None:
                    m.add(keel(g(w), g(l), g(hg) * (0.86 + 0.28 * ((i * 7 + (x > 0) * 3) % 5) / 4), slot).xform(frame(nn), P0), auto=True)
    row((-0.115, 0.115), np.linspace(-2.02, -1.12, 7), (0.150, 0.215), (0.20, 0.26), (0.085, 0.165))
    row((-0.30, 0.30), np.linspace(-1.74, -1.10, 4), (0.12, 0.17), (0.18, 0.22), (0.06, 0.10))
    row((-0.13, 0.13), np.linspace(0.98, 2.42, 8), (0.20, 0.13), (0.26, 0.22), (0.150, 0.160))
    row((0,), np.linspace(2.56, 3.56, 5), (0.12, 0.09), (0.27, 0.23), (0.260, 0.200))
    row((0,), (4.50, 4.68), (0.05, 0.04), (0.18, 0.15), (0.10, 0.07))
    row((-0.36, 0.36), np.linspace(0.92, 1.50, 4), (0.16, 0.12), (0.20, 0.18), (0.085, 0.07))
    for sx in (1, -1):                                                       # เกล็ดปุ่มข้างลำตัว แขน
        for y, z in ((-0.42, 1.20), (-0.18, 1.12), (0.06, 1.18), (0.30, 1.10), (0.54, 1.16), (-0.30, 0.92), (0.18, 0.90), (0.42, 0.88)):
            c, n = snap(b, (0.70 * sx, y, z))
            m.add(keel(0.15, 0.19, 0.055).xform(frame(n), c), auto=True)
        for p in ((0.80, -0.72, 1.30), (0.98, -0.66, 1.22), (0.70, 0.78, 1.28), (0.90, 0.72, 1.24)):
            c, n = snap(b, (p[0] * sx, p[1], p[2]))
            m.add(keel(0.16, 0.20, 0.080).xform(frame(n, (sx * 0.8, 0.4, 0)), c), auto=True)
    for p, w in (((0.215, -2.20, 1.56), 0.11), ((0.235, -2.36, 1.60), 0.10), ((0.09, -2.12, 1.60), 0.10), ((0.265, -2.08, 1.47), 0.12), ((0.055, -2.42, 1.53), 0.08), ((0.045, -2.62, 1.49), 0.07), ((0.040, -2.76, 1.46), 0.055), ((0.036, -2.88, 1.42), 0.045)):   # มงกุฎเกล็ดท้ายทอย
        for sx in (1, -1):
            c, n = snap(h, HP((p[0] * sx, p[1], p[2])))
            m.add(keel(w * 1.2, w * 1.9, w * 0.95).xform(frame(n, (sx * 0.25, 1, 0.1)), c), bone="head")


def corrugated(w, l, n, amp, skip=(), rows=3):
    """สังกะสีลอนพับยู่ เห็นสองด้าน"""
    V, F, c = [], [], []
    for r in range(rows + 1):
        for i in range(2 * n + 1):
            x, y = (i / (2 * n) - 0.5) * w, (r / rows - 0.5) * l
            V.append((x, y, amp * (1 if i % 2 else -1) + 0.05 * math.sin(r * 1.9 + i * 0.35)))
            c.append(0.55 + 0.45 * (0.5 + 0.5 * math.sin(i * 1.3 + r * 2.1)) if (i * 5 + r * 3) % 7 else 0.38)
    m = 2 * n + 1
    for r in range(rows):
        for i in range(2 * n):
            if (r, i) not in skip:
                F.append((r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i))
    return two_sided(V, F, ZINC, c, 20)


def stall(m, b):
    rot = S.rot_xyz
    top = lambda x, y, up=0.0: (lambda q: S.v3((x, y, 1.4)) if q is None else q + S.v3((0, 0, up)))(b.drop((x, y, 2.6))[0])
    # ---- โครงเหล็กแผงลอยบิดงอฝังในเกล็ด
    for x, pts in ((0.36, (-1.02, -0.62, -0.15, 0.35, 0.78)), (-0.34, (-0.92, -0.50, -0.10, 0.30, 0.70))):
        P = [top(x + 0.03 * math.sin(y * 5), y, 0.045 + 0.05 * math.cos(y * 4)) for y in pts]
        P[0] = P[0] + S.v3((0, -0.10, 0.16))
        m.add(S.pipe(P, 0.036, RUSTG, 4, 7), bone="stall")
    for y, lean in ((-0.60, 0.05), (-0.02, -0.06), (0.52, 0.04)):
        P = [b.near((-0.78, y, 1.06))[0], b.near((-0.64, y + lean, 1.42))[0] + S.v3((-0.02, 0, 0.05)), top(-0.24, y + lean, 0.08), top(0.12, y, 0.10), b.near((0.62, y - lean, 1.44))[0] + S.v3((0.02, 0, 0.05)), b.near((0.78, y, 1.02))[0]]
        m.add(S.pipe(P, 0.032, RUSTG, 4, 9), bone="spine2" if y < 0.2 else "spine1")
    # ---- สังกะสีลอน: แผ่นใหญ่คลุมไหล่ซ้าย แผ่นเล็กเผยอหลังขวา
    m.add(corrugated(1.06, 0.98, 6, 0.030, {(0, 0), (0, 1), (2, 10), (2, 11), (1, 11), (0, 5)}).xform(rot((6, 30, -10)), (0.50, -0.42, 1.665)), bone={"stall": 0.6, "chest": 0.4})
    m.add(corrugated(0.80, 0.74, 4, 0.028, {(0, 7), (2, 0), (0, 6)}).xform(rot((-20, -34, 16)), (-0.46, 0.44, 1.60)), bone="stall")
    # ---- กระทะฝังไหล่ขวาเหมือนเกล็ดใบใหญ่
    c, n = b.near((-0.56, -0.74, 1.66))
    m.add(S.lathe([(0.255, 0.0), (0.275, 0.012), (0.235, 0.070), (0.130, 0.125), (0.0, 0.145)], IRON, 11, c - n * 0.015, axis=n), bone="chest")
    # ---- ร่มแม่ค้าหัก: กางเอียงมาข้างหน้าเป็นพัดหลังหัว
    ax = S.norm(S.v3((0.22, -0.52, 0.83)))
    hub = S.v3((0.30, -0.06, 2.16))
    base = top(0.08, 0.34, -0.05)
    m.add(S.pipe([base, base * 0.45 + hub * 0.55 + S.v3((0.03, 0.02, 0)), hub + ax * 0.10], (0.030, 0.026, 0.020), RUST, 5, 5), bone="umb1")
    B = S.basis_from_dir(ax, (0, 0, 1))
    nr, Rr = 9, 1.02
    tip = lambda i, t, drop=0.30: hub + (B @ S.v3((math.cos(2 * math.pi * i / nr + 0.2), math.sin(2 * math.pi * i / nr + 0.2), 0))) * Rr * t - ax * drop * t * t
    for i in range(nr):
        if i == 2:                                                           # ซี่หักห้อย
            k = tip(i, 0.55)
            P = [hub, tip(i, 0.3), k, k + S.v3((0.06, -0.05, -0.34))]
        elif i in (4, 5):                                                    # ซี่กุดฝั่งป้าย
            P = [hub, tip(i, 0.18), tip(i, 0.34 if i == 4 else 0.42)]
        elif i == 7:                                                         # ซี่ดีดกลับขึ้น
            P = [hub, tip(i, 0.4), tip(i, 0.75, 0.05), tip(i, 1.05, -0.32)]
        else:
            P = [hub, tip(i, 0.35), tip(i, 0.7), tip(i, 1.06)]
        m.add(S.pipe(P, (0.017, 0.015, 0.009), IRON, 3, 4), bone="umb2")
    for i, end in ((0, (1.0, 0.82, 0.97)), (3, (0.80, 0.42, 0.30)), (6, (0.45, 0.62, 0.98)), (8, (0.96, 0.99, 0.99)), (1, (0.52, 0.36, 0.44))):       # ผ้าร่มที่ยังเหลือ ชายขาด
        V, F, fs, c = [hub + ax * 0.02], [], [], [0.9]
        for r in (1, 2, 3):
            for k in range(3):
                t = end[k] * r / 3
                q = tip(i + k / 2, t)
                V.append(q + ax * (0.022 - 0.05 * (k == 1) * t))
                c.append((0.95, 0.80, 0.55)[r - 1])
        F += [(0, 1, 2), (0, 2, 3)]
        fs += [RED if i % 2 else CREAM] * 2
        for r in range(2):
            for k in range(2):
                a = 1 + r * 3 + k
                F.append((a, a + 3, a + 4, a + 1))
                fs.append(RED if (i % 2) ^ (r == 1) else CREAM)
        m.add(two_sided(V, F, RED, c, 40, fs), bone="umb2")
    # ---- ป้ายนีออนรูปชาม เอียงพิงขวา
    R = np.stack([S.norm(np.cross(S.v3((0, 0, 1)), S.v3((-0.70, -0.60, 0.40)))), np.zeros(3), S.norm(S.v3((-0.70, -0.60, 0.40)))], 1).astype(np.float32)
    R[:, 1] = np.cross(R[:, 2], R[:, 0])
    R = R @ rot((0, 0, -13))
    at = S.v3((-0.60, 0.00, 2.00))
    put = lambda ch: ch.xform(R, at)                                         # ป้าย: x ขวา y บน z หน้า
    m.add(put(S.bbox((0, 0, -0.03), (0.56, 0.37, 0.055), SOOT, 0.022)), bone="sign")
    m.add(put(S.bbox((0, 0, 0.026), (0.49, 0.30, 0.010), DARK)), bone="sign")
    for a in (28, -28):
        m.add(put(S.bbox((0, 0, -0.095), (0.58, 0.024, 0.014), RUSTG, 0, (0, 0, a))), bone="sign")
    for x0, y0 in ((-0.38, -0.34), (0.30, -0.34)):
        a = R @ S.v3((x0, y0, -0.04)) + at
        m.add(S.pipe([a, (a + top(float(a[0]) * 0.7, 0.05)) / 2 + S.v3((0.02, 0.03, 0)), top(float(a[0]) * 0.7, 0.05, -0.05)], 0.022, RUSTG, 4, 3), bone="sign")
    z = 0.058
    tube = lambda pts, slot, bn, n=None, r=0.016: m.add(put(S.pipe([(x, y, z) for x, y in pts], r, slot, 4, n)), bone=bn)
    # ก้างปลา: หัวปลาตาย (ตากากบาท) กระดูกสันหลัง ซี่ก้าง — บางหลอดขาดแล้ว
    tube([(0.09, 0.150), (0.25, 0.125), (0.40, 0.020), (0.27, -0.005), (0.36, -0.085), (0.23, -0.140), (0.09, -0.150), (0.055, 0.0), (0.09, 0.150)], NEON, "neon")
    tube([(0.150, 0.090), (0.215, 0.025)], NEON, "neon", r=0.013)
    tube([(0.150, 0.025), (0.215, 0.090)], NEON, "neon", r=0.013)
    tube([(0.055, 0.0), (-0.31, 0.0)], NEON, "neon")
    for x, h, lit in ((-0.035, 0.165, 1), (-0.125, 0.140, 0), (-0.215, 0.105, 1)):
        for u in (1, -1):
            tube([(x + 0.035, 0.0), (x - 0.025, h * u)], NEON if lit else KEEL, "neon" if lit else "sign", r=0.014)
    tube([(-0.31, 0.0), (-0.42, 0.170)], NEON, "neon")
    tube([(-0.31, 0.0), (-0.42, -0.170)], NEON, "neon")
    tube([(-0.42, 0.170), (-0.375, 0.0), (-0.42, -0.170)], KEEL, "sign", r=0.014)
    # ---- สายหลอดไฟดับ ห้อยจากร่มไปป้ายแล้วลากไปหลัง
    a, e = hub - ax * 0.06, R @ S.v3((0.50, 0.36, 0)) + at
    f = top(0.30, 0.86, 0.10)
    for p0, p1, sag, nb in ((a, e, 0.20, 2), (a, f, 0.30, 3)):
        P = [p0 + (p1 - p0) * t - S.v3((0, 0, sag * 4 * t * (1 - t))) for t in (0, 0.25, 0.5, 0.75, 1)]
        m.add(S.pipe(P, 0.009, DARK, 3, 7), bone={"umb1": 0.5, "stall": 0.5})
        for k in range(nb):
            t = (k + 1) / (nb + 1)
            q = p0 + (p1 - p0) * t - S.v3((0, 0, sag * 4 * t * (1 - t)))
            m.add(S.lathe([(0.016, 0.0), (0.017, -0.035), (0.040, -0.075), (0.028, -0.110), (0.0, -0.122)], CREAM, 5, q, fslots=[SOOT, CREAM]), bone={"umb1": 0.5, "stall": 0.5})
    # ---- ผ้าใบแผงลอยริ้วขาด พาดเฉียงคลุมสะโพกขวา
    N, L = 7, 8
    V, F, fs, c = [], [], [], []
    for r in range(L):
        t = r / (L - 1)
        y = 0.40 + 1.42 * t
        for i in range(N + 1):
            x = -0.78 + 0.80 * i / N + 0.20 * t
            q, n = b.drop((x, y, 2.6))
            if q is None or n[2] < 0.35:
                q, n = b.near((x, y, 1.42 - 0.35 * t))
            V.append(q + n * (0.075 + 0.045 * (i % 2) + 0.03 * math.sin(r * 1.7 + i)) + S.v3((0, 0, 0.02)))
            c.append(1.0 - 0.45 * t)
    end = (5, 7, 6, 7, 4, 7, 6)
    for i in range(N):
        for r in range(end[i]):
            a = r * (N + 1) + i
            F.append((a, a + 1, a + N + 2, a + N + 1) if r < end[i] - 1 else (a, a + 1, a + N + 1 + (i % 2)))
            fs.append(RED if i % 2 else CREAM)
    ch = two_sided(V, F, RED, c, 40, fs)
    y = ch.v[:, 1]
    k = np.clip((y - 0.40) / 0.47, 0, 2.999)
    i0 = np.floor(k).astype(int)
    ch.w = {n: np.where(i0 == q, 1 - (k - i0) * 0.5, np.where(i0 == q - 1, (k - i0) * 0.5, 0)).astype(np.float32) for q, n in enumerate(("tarp1", "tarp2", "tarp3"))}
    m.chunks.append(ch)
    # ---- เก้าอี้พลาสติกติดหลังซ้าย
    Rs, a = rot((-38, 26, 40)), top(0.30, 0.66, 0.06)
    m.add(S.bbox((0, 0, 0), (0.17, 0.17, 0.024), PLASTIC, 0.016).xform(Rs, a), bone="spine1")
    for x, y0 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m.add(S.loft([dict(c=(x * 0.130, y0 * 0.130, 0.0), r=0.040), dict(c=(x * 0.172, y0 * 0.172, 0.32 if (x, y0) != (1, 1) else 0.16), r=0.022)], PLASTIC, 4).xform(Rs, a), bone="spine1")
    # ---- โซ่ล่ามคอขาดครึ่งท่อน (มีคนเคยพยายามล่ามมัน)
    P = []
    for i in range(13):
        a = math.radians(-118 + 236 * i / 12)
        P.append(b.near((math.sin(a) * 0.62, -1.16 - 0.04 * math.cos(a), 1.26 - math.cos(a) * 0.62)))
    for i in range(12):
        if i == 9:
            continue
        p, n = (P[i][0] + P[i + 1][0]) / 2, S.norm(P[i][1] + P[i + 1][1])
        d = P[i + 1][0] - P[i][0]
        u = n if i % 2 else np.cross(S.norm(d), n)
        m.add(link(p + n * 0.035, d, u, 0.068, 0.042, 0.021), bone={"chest": 0.5, "neck1": 0.5})
    for i in range(7):                                                       # ปลายโซ่ห้อยจากไหล่
        z0 = 1.32 - 0.135 * i
        m.add(link((0.655 + 0.018 * i, -1.04 - 0.014 * i, z0), (0.10, -0.08, -1), (1, 0, 0.1) if i % 2 else (0.1, 1, 0), 0.068, 0.042, 0.021), bone=("chain1", "chain1", "chain2", "chain2", "chain3", "chain3", "chain3")[i])
    # ---- ฝาท่อเหล็กครึ่งซีกฝังปลายหาง = ขวาน
    Rg = rot((0, 34, 0))
    cg = S.v3((0, 4.02, 0.21))
    gp = lambda y, z: Rg @ S.v3((0, y, z)) + cg
    Rg_ = 0.54
    m.add(S.pipe([gp(math.cos(a) * Rg_, math.sin(a) * Rg_) for a in np.linspace(math.pi, 0.0, 10)], 0.042, RUSTG, 4, 10), bone="tail7")
    m.add(S.pipe([gp(-Rg_ * 1.02, 0.0), gp(Rg_ * 1.02, 0.0)], 0.046, RUSTG, 4), bone="tail7")
    for y in (-0.33, -0.11, 0.11, 0.33):
        z1 = math.sqrt(Rg_ ** 2 - y * y)
        m.add(S.pipe([gp(y, 0), gp(y + (0.06 if y == 0.11 else 0), z1 * (0.62 if y == 0.11 else 1))], 0.028, RUSTG, 4), bone="tail7")
    m.add(S.pipe([gp(-0.43, 0.32), gp(0.02, 0.30)], 0.022, RUSTG, 4), bone="tail7")


build()
