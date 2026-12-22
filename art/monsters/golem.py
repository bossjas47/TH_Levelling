"""โกเลมเสาปูน (แรงค์ C) - เสาอาคารที่ถูกทุบทิ้งแล้วผลึกใต้ดินดูดเศษมาต่อกันเอง
แขนซ้ายคือหัวเสาทั้งท่อน แขนขวาคือเสาเข็มแตกที่เหล็กเส้นงอเป็นกรงเล็บ หลังมีตอเสาหักเหล็กโผล่เหมือนมงกุฎ

ไฟล์นี้มีตัวช่วยงานผิวแข็งของเกต C ด้วย (poly block crystal rebar decal และ Rig แบบแตกเป็นกองหินได้) สคริปต์อื่นของเกตนี้ import ไปใช้"""
import itertools
import math
import os
import random
import sys

import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

F = np.float32


# ================================================================ ตัวช่วยงานผิวแข็ง (ใช้ร่วมกันทั้งเกต C)
def poly(planes, slot=0, angle=9.0, eps=2e-5):
    """ก้อนนูนเหลี่ยมคมจากระนาบ [(ทิศออก, ระยะจากจุดกำเนิด, ช่องสี), ...]"""
    N = np.array([np.asarray(p[0], float) / np.linalg.norm(p[0]) for p in planes])
    D = np.array([p[1] for p in planes], float)
    i, j, k = np.array(list(itertools.combinations(range(len(N)), 3))).T
    cr = np.cross(N[j], N[k])
    det = (N[i] * cr).sum(1)
    ok = np.abs(det) > 1e-5
    i, j, k, cr, det = i[ok], j[ok], k[ok], cr[ok], det[ok]
    P = (D[i, None] * cr + D[j, None] * np.cross(N[k], N[i]) + D[k, None] * np.cross(N[i], N[j])) / det[:, None]
    P = P[(P @ N.T <= D + eps).all(1)]
    V = []
    for p in P:
        if not any(abs(p - q).max() < 1.5e-3 for q in V):
            V.append(p)
    V = np.array(V)
    faces, fs = [], []
    for m in range(len(N)):
        on = np.nonzero(np.abs(V @ N[m] - D[m]) < 2.5e-3)[0]
        if len(on) < 3:
            continue
        c = V[on].mean(0)
        u = np.cross(N[m], (0, 0, 1.0) if abs(N[m][2]) < 0.9 else (1.0, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(N[m], u)
        a = np.arctan2((V[on] - c) @ w, (V[on] - c) @ u)
        faces.append(tuple(int(x) for x in on[np.argsort(a)]))
        fs.append(planes[m][2] if len(planes[m]) > 2 else slot)
    return S.Chunk(V, faces, slot, None, angle, fslot=fs)


def block(half, slot=0, seed=0, chip=0.03, raw=2, taper=1.0, wob=0.0, cuts=(), raws=0.55, top=None, dent=0.25):
    """ท่อนคอนกรีตบิ่น: กล่องลบเหลี่ยมสุ่ม  taper = ขนาดปลาย +z เทียบโคน (เลขเดียวหรือ (x, y))  cuts = [(ทิศ, ระยะ, ช่องสี)] รอยแตกเพิ่ม"""
    rnd = random.Random(seed)
    hx, hy, hz = half
    tx, ty = taper if hasattr(taper, "__len__") else (taper, taper)
    mid, tan = (hx * (1 + tx) / 2, hy * (1 + ty) / 2), (hx * (1 - tx) / (2 * hz), hy * (1 - ty) / (2 * hz))
    w = lambda: rnd.uniform(-wob, wob) / 57.3
    at = lambda ax, z: (hx, hy)[ax] * (1 + ((tx, ty)[ax] - 1) * (z / hz + 1) / 2)
    pl = []
    for ax in (0, 1):
        for s in (-1, 1):
            n = np.array([w(), w(), 0.0])
            n[ax] = s
            n[2] = tan[ax] + w()
            p = np.zeros(3)
            p[ax] = s * mid[ax]
            n /= np.linalg.norm(n)
            pl.append((n, float(n @ p), slot))
    for s in (-1, 1):
        n = np.array([w(), w(), s])
        n /= np.linalg.norm(n)
        pl.append((n, float(n @ (0, 0, s * hz)), (top if top is not None and s > 0 else slot)))
    r = lambda: raw if rnd.random() < raws else slot
    for sx in (-1, 1):
        for sy in (-1, 1):
            n = np.array([sx * rnd.uniform(0.8, 1.2), sy * rnd.uniform(0.8, 1.2), 0.0])
            n /= np.linalg.norm(n)
            pl.append((n, float(n @ (sx * mid[0], sy * mid[1], 0)) - chip * rnd.uniform(0.35, 1.1), r()))
    for sz in (-1, 1):
        for ax in (0, 1):
            for s in (-1, 1):
                n = np.array([w(), w(), sz * rnd.uniform(0.75, 1.2)])
                n[ax] = s * rnd.uniform(0.8, 1.2)
                n /= np.linalg.norm(n)
                p = np.zeros(3)
                p[ax], p[2] = s * at(ax, sz * hz), sz * hz
                pl.append((n, float(n @ p) - chip * rnd.uniform(0.3, 1.0), r()))
        for sx in (-1, 1):
            for sy in (-1, 1):
                if rnd.random() > 0.62:
                    continue
                n = np.array([sx * rnd.uniform(0.5, 1.4), sy * rnd.uniform(0.5, 1.4), sz * rnd.uniform(0.5, 1.4)])
                n /= np.linalg.norm(n)
                big = 3.4 if rnd.random() < dent else 1.5
                pl.append((n, float(n @ (sx * at(0, sz * hz), sy * at(1, sz * hz), sz * hz)) - chip * big * rnd.uniform(0.8, 1.3), raw))
    pl += [(np.asarray(n, float), d, sl) for n, d, sl in cuts]
    return poly(pl, slot)


def decal(shapes, face, half, taper=1.0, off=0.006):
    """ลายแบนติดหน้าท่อนปูน: shapes = [(จุด 2 มิติ (u ขวา, v ตาม z), ช่องสี)]  face = '-y' '+y' '+x' '-x' '+z' '-z'"""
    hx, hy, hz = half
    tx, ty = taper if hasattr(taper, "__len__") else (taper, taper)
    s = 1 if face[0] == "+" else -1
    V, faces, fs = [], [], []
    for pts, sl in shapes:
        a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if abs(a) < 1e-9:
            continue
        pts = pts if a > 0 else pts[::-1]
        o = len(V)
        for u, v in pts:
            if face[1] == "y":
                V.append((-s * u, s * (hy * (1 + (ty - 1) * (v / hz + 1) / 2) + off), v))
            elif face[1] == "x":
                V.append((s * (hx * (1 + (tx - 1) * (v / hz + 1) / 2) + off), s * u, v))
            else:
                V.append((u, s * v, s * (hz + off)))
        faces.append(tuple(range(o, len(V))))
        fs.append(sl)
    return S.Chunk(V, faces, fs[0], None, 5.0, fslot=fs)


def _clip2(pts, n, d):
    out = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        sa, sb = a[0] * n[0] + a[1] * n[1] - d, b[0] * n[0] + b[1] * n[1] - d
        if sa <= 0:
            out.append(a)
        if sa * sb < 0:
            t = sa / (sa - sb)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def hazard(w, h, n=5, c=(0, 0), slots=(4, 5), slant=0.9, seed=1, wear=0.3):
    """แถบเตือนเฉียงสีซีด บางช่องลอกหายหรือแหว่ง -> รายการ shapes ให้ decal"""
    rnd = random.Random(seed)
    span = w + h * slant
    out = []
    for i in range(n * 2):
        a0, a1 = -span / 2 + span * i / (n * 2), -span / 2 + span * (i + 1) / (n * 2)
        p = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        p = _clip2(_clip2(p, (1, slant), a1), (-1, -slant), -a0)
        if len(p) >= 3 and rnd.random() < wear:
            t = rnd.uniform(-0.2, 0.7) * h / 2
            p = _clip2(p, (rnd.uniform(-0.5, 0.5), rnd.choice((-1, 1))), t)
        if len(p) >= 3:
            out.append(([(x + c[0], y + c[1]) for x, y in p], slots[i % 2]))
    return out


def crack(p, q, w=0.02, seed=1, n=5, amp=0.16, slot=5, end=0.0):
    """รอยแตกซิกแซกจาก p ไป q เรียวแหลมที่ปลาย -> shapes ให้ decal"""
    rnd = random.Random(seed)
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    L = np.linalg.norm(d)
    d /= L
    m = np.array([-d[1], d[0]])
    pts = [p + d * L * i / n + m * (0 if i in (0, n) else rnd.uniform(-amp, amp) * L * 0.5) for i in range(n + 1)]
    ws = [w * (1 - (1 - end) * i / n) * rnd.uniform(0.7, 1.25) for i in range(n + 1)]
    ws[-1] = w * end
    L_, R_ = [pt + m * k / 2 for pt, k in zip(pts, ws)], [pt - m * k / 2 for pt, k in zip(pts, ws)]
    out = []
    for i in range(n):
        out.append(([tuple(R_[i]), tuple(R_[i + 1]), tuple(L_[i + 1]), tuple(L_[i])] if ws[i + 1] > 1e-6 else [tuple(R_[i]), tuple(pts[i + 1]), tuple(L_[i])], slot))
    return out


def dots(pts, r, slot=5, n=6):
    """รูเหล็กค้ำแบบหล่อ"""
    return [([(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)], slot) for x, y in pts]


def bar(x0, y0, x1, y1, slot):
    return ([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], slot)


def crystal(base, d, L, r, seed=0, n=6, tip=0.36, sink=0.12, slots=(25, 27, 25, 24, 27, 25), tips=(24, 25, 24, 26, 25, 24), shade=(0.5, 0.85, 1.0)):
    """แท่งผลึกหกเหลี่ยมปลายเฉียง แต่ละหน้าคนละเฉดของสีเรืองเดียวกัน โคนเข้มปลายสว่าง"""
    rnd = random.Random(seed)
    a0 = rnd.random() * 6.28
    V, C = [], []
    ang = [a0 + 2 * math.pi * (i + rnd.uniform(-0.2, 0.2)) / n for i in range(n)]
    rad = [r * rnd.uniform(0.84, 1.14) for _ in range(n)]
    for a, q in zip(ang, rad):
        V.append((math.cos(a) * q * 0.72, math.sin(a) * q * 0.72, -sink * L))
        C.append(shade[0])
    for a, q in zip(ang, rad):
        V.append((math.cos(a) * q, math.sin(a) * q, L * (1 - tip) + rnd.uniform(-0.10, 0.10) * L))
        C.append(shade[1])
    t = rnd.random() * 6.28
    V.append((math.cos(t) * r * 0.32, math.sin(t) * r * 0.32, L))
    C.append(shade[2])
    faces, fs = [], []
    o = rnd.randrange(6)
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, n + j, n + i), (n + i, n + j, 2 * n)]
        fs += [slots[(i + o) % len(slots)], tips[(i + o) % len(tips)]]
    ch = S.Chunk(V, faces, 24, None, 8.0, color=np.repeat(np.array(C, F)[:, None], 3, 1), fslot=fs)
    return ch.xform(S.basis_from_dir(d), base)


def rebar(pts, r=0.017, slot=3, n=None, seg=5):
    """เหล็กเส้นงอ (หนากว่าจริงนิดหน่อยให้เห็นจากกล้องเกม)"""
    return S.pipe(pts, r, slot, seg, n or (2 if len(pts) == 2 else len(pts) * 2), angle=60)


def frame(bones, n, up=(0, -1, 0)):
    """กรอบของแขนขา: z ไล่ตามกระดูก x ออกข้าง y หันหน้า -> (R, จุดหัว)"""
    h, t = np.array(bones[n][1], float), np.array(bones[n][2], float)
    return S.basis_from_dir(t - h, up), h


class Model(M.Model):
    """M.Model ที่ชิ้นเรืองแสงไม่โดนเงาอม และเพิ่มก้อนตัวแทน (กล่อง) ให้เงาอมของงานผิวแข็ง"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.lit = []
        self.proxy = S.Sculpt()

    def glow(self, ch, bone=None, mir=False):
        n = len(self.chunks)
        self.add(ch, bone, mir)
        self.lit += self.chunks[n:]
        return self

    def solid(self, ch, half, R, t, bone=None):
        """ท่อนปูน + กล่องตัวแทนสำหรับเงาอม"""
        R, t, h = np.asarray(R, F), S.v3(t), S.v3(half) * 0.97

        def fn(P):
            q = np.abs((P - t) @ R) - h
            return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0)

        e = np.abs(R) @ h
        self.proxy.items.append((S.Prim(fn, t - e, t + e), 0.0, "+", None))
        return self.add(ch.xform(R, t), bone)

    def _occlusion(self, P, N):
        if any(P is c.v for c in self.lit):
            return np.ones(len(P), F)
        self.field = [self.proxy] if self.proxy.items else []
        return super()._occlusion(P, N)

    def ground_shade(self, z0=0.0, z1=1.5, lo=0.7):
        """ยิ่งต่ำยิ่งคล้ำ ให้สายตาอยู่ที่ครึ่งบน"""
        lit = {id(c) for c in self.lit}
        for c in self.chunks:
            if id(c) not in lit:
                c.c = c.c * (lo + (1 - lo) * np.clip((c.v[:, 2:3] - z0) / (z1 - z0), 0, 1)).astype(F)


class Rig(A.Humanoid):
    """A.Humanoid ที่เพิ่มช่องสำหรับตัวหนัก
      rhw / lhw = (r, f, u, น้ำหนัก 0..1) ตำแหน่งข้อมือแบบพิกัดโลก หน่วยเมตรจริง (ปักหมัดหรือไม้เท้ากับพื้น ไม่ลื่นตามลำตัว)
      rhr / lhr = (yaw, pitch, roll, น้ำหนัก) ทิศมือแบบพิกัดโลก เทียบท่าพัก
      rub = (0..1,) แตกเป็นกองหินบนพื้น (เรียก rubble() เตรียมก่อน)
      fk '!กระดูก' = (r, f, u) เมตร เลื่อนชิ้นตามแกนตัวของพ่อ   fk '*กระดูก' = (s, s, s) ย่อขยาย (เต้น หรี่ ดับ)"""
    EXTRA = dict(rhw=(0, 0, 0, 0), lhw=(0, 0, 0, 0), rhr=(0, 0, 0, 0), lhr=(0, 0, 0, 0), rub=(0,))

    def __init__(self, rig):
        super().__init__(rig)
        self.pile = {}

    def _trunk(self, c):
        """กรอบอกและกึ่งกลางไหล่ (สูตรเดียวกับ A.Humanoid.solve)"""
        rg, s = self.rig, self.scale
        Dh, half = A.ypr(*c["hrot"]), A.ypr(*(np.asarray(c["chest"], float) * 0.5))
        Ds = Dh @ half
        Dc = Ds @ half
        P = rg.head("hips") + A._rfu(c["hip"]) * s
        P = P + Dh @ (rg.head("spine") - rg.head("hips"))
        P = P + Ds @ (rg.head("chest") - rg.head("spine"))
        return Dc, P + Dc @ ((rg.head("upperarm.L") + rg.head("upperarm.R")) / 2 - rg.head("chest"))

    def fk_pass(self, out, loc):
        rg, D, P = self.rig, {}, {}
        for n in self.order:
            p, R0 = self.parent[n], rg.rest[n]
            Dp = D[p] if p else np.eye(3)
            D[n] = Dp @ R0 @ out[n] @ R0.T
            P[n] = (P[p] + Dp @ (rg.head(n) - rg.head(p) + R0 @ loc.get(n, np.zeros(3)))) if p else rg.head(n) + R0 @ loc.get(n, np.zeros(3))
        return D, P

    def solve(self, c, fk=None):
        rg, c, fk = self.rig, {**self.EXTRA, **c}, fk or {}
        for w, k in (("rhw", "rh"), ("lhw", "lh")):
            v = c[w]
            if v[3] > 1e-4:
                Dc, mid = self._trunk(c)
                q = Dc.T @ (A._rfu(v[:3]) - mid) / self.scale
                c[k] = np.asarray(c[k], float) * (1 - v[3]) + np.array([-q[0], -q[1], q[2]]) * v[3]
        out, h = super().solve(c, fk)
        loc = {"hips": h}
        for w, n in (("rhr", "hand.R"), ("lhr", "hand.L")):
            v = c[w]
            if v[3] > 1e-4:
                D, _ = self.fk_pass(out, loc)
                a = Matrix(out[n]).to_quaternion()
                b = Matrix(rg.rest[n].T @ D[self.parent[n]].T @ A.ypr(*v[:3]) @ rg.rest[n]).to_quaternion()
                out[n] = np.array(a.slerp(b, float(v[3])).to_matrix())
        for k, v in fk.items():
            if k[0] == "!":
                loc[k[1:]] = loc.get(k[1:], np.zeros(3)) + rg.rest[k[1:]].T @ A._rfu(v)
        if c["rub"][0] > 1e-4 and self.pile:
            self._crumble(out, loc, float(c["rub"][0]))
        return out, loc

    # ---- กองหิน
    def rubble(self, chunks, spots, delay=None):
        """spots: กระดูก -> (x, y, (yaw, pitch, roll), z เสริม) จุดที่ชิ้นไปกองบนพื้น  ความสูงคำนวณจากเมชจริงไม่ให้จมหรือลอย"""
        own = {}
        for b in self.order:                                                 # ชิ้นลูก (เช่นกรงเล็บ) นับรวมกับชิ้นแม่ที่ลงไปกอง
            q = b
            while q and q not in spots:
                q = self.parent[q]
            own.setdefault(q, []).append(b)
        for n, (x, y, rot, z) in spots.items():
            V = np.concatenate([c.v[c.w[b] > 0.6] for c in chunks if c.w for b in own[n] if b in c.w])
            h, D = self.rig.head(n), S.rot_xyz((rot[1], rot[2], rot[0])).astype(float)
            q = (V - h) @ D.T
            m = (q.min(0) + q.max(0)) / 2
            self.pile[n] = (D, np.array([x - m[0], y - m[1], z - q[:, 2].min()]), (delay or {}).get(n, 0.0))

    def _crumble(self, out, loc, p):
        rg = self.rig
        D, P = self.fk_pass(out, loc)
        for n, (Dt, Pt, dl) in self.pile.items():
            x = min(max((p - dl) / (1 - 0.45), 0), 1)
            if x <= 0:
                continue
            f = min(1.0, (x / 0.72) ** 2)                                     # ตกแบบแรงโน้มถ่วง แล้วเด้งเบา ๆ
            b = 0.0 if x < 0.72 else 0.055 * math.sin(math.pi * (x - 0.72) / 0.28)
            q = Matrix(D[n]).to_quaternion().slerp(Matrix(Dt).to_quaternion(), min(1.0, x / 0.80))
            e = 1 - (1 - min(1.0, x / 0.85)) ** 2
            P[n] = np.array([P[n][0] + (Pt[0] - P[n][0]) * e, P[n][1] + (Pt[1] - P[n][1]) * e, P[n][2] + (Pt[2] - P[n][2]) * f + b])
            D[n] = np.array(q.to_matrix())
        for n in self.order:
            p_ = self.parent[n]
            if p_ is None:
                continue
            if n not in self.pile:                                           # ชิ้นที่ไม่ได้กำหนดจุดกอง ติดไปกับพ่อ
                R0 = rg.rest[n]
                D[n] = D[p_] @ R0 @ out[n] @ R0.T
                P[n] = P[p_] + D[p_] @ (rg.head(n) - rg.head(p_) + R0 @ loc.get(n, np.zeros(3)))
            out[n] = rg.rest[n].T @ D[p_].T @ D[n] @ rg.rest[n]
            loc[n] = rg.rest[n].T @ (D[p_].T @ (P[n] - P[p_]) - (rg.head(n) - rg.head(p_)))

    # ---- คลิป
    def clip(self, name, keys, loop=False, over=None):
        ks, cur, cfk = [], {**A.DEFAULT, **self.EXTRA}, {}
        for t, e, d, fk in keys:
            cur, cfk = {**cur, **d}, {**cfk, **fk}
            ks.append([t, e, cur, cfk])
        if loop and len(ks) > 1:
            ks[-1][2:] = ks[0][2:]
        for w in ("rhw", "lhw", "rhr", "lhr"):                               # คีย์ที่น้ำหนัก 0 ยืมพิกัดจากคีย์ข้าง ๆ ทางเดินมือจะได้ตรง
            for i, k in enumerate(ks):
                if k[2][w][3] < 1e-4:
                    for j in (i + 1, i - 1):
                        if 0 <= j < len(ks) and ks[j][2][w][3] > 1e-4:
                            k[2] = {**k[2], w: tuple(ks[j][2][w][:3]) + (0.0,)}
                            break
        nf = max(1, round(ks[-1][0] * A.FPS))
        fr = []
        for f in range(nf + 1):
            c, fk = self._sample(ks, ks[-1][0] * f / nf)
            if over:
                c = dict(over(f / nf, dict(c)))
                fk = {**fk, **c.pop("fk", {})}
            fr.append((c, fk))
        return self.bake(name, fr)

    def bake(self, name, frames):
        quats, locs, scl = {n: [] for n in self.order}, {}, {}
        for i, (c, fk) in enumerate(frames):
            B, loc = self.solve(c, fk)
            for n in self.order:
                q = Matrix(B[n]).to_quaternion()
                if quats[n] and quats[n][-1].dot(q) < 0:
                    q.negate()
                quats[n].append(q)
                if n in loc or n in locs:
                    locs.setdefault(n, [np.zeros(3)] * i).append(loc.get(n, np.zeros(3)))
            for k, v in fk.items():
                if k[0] == "*":
                    scl.setdefault(k[1:], [1.0] * i).append(float(v[0]))
            for n, a in scl.items():
                if len(a) < i + 1:
                    a.append(1.0)
        act = A.write_action(self.rig.obj, name, quats, locs, scl)
        self.actions.append(act)
        return act


# ================================================================ โกเลม
NAME = "golem"
PAL = {0: "#5b5762", 1: "#3f3c49", 2: "#7f7782", 3: "#8f4d33", 4: "#a5853c", 5: "#1f1c26", 6: "#2a2632", 7: "#4c4a5a",
       24: "#c77dff", 25: "#9350f2", 26: "#ecd0ff", 27: "#6430c4"}

BONES = {
    "root": (None, (0, 0, 0), (0, 0.12, 0)),
    "hips": ("root", (0, 0.14, 0.92), (0, 0.12, 1.08)),
    "spine": ("hips", (0, 0.12, 1.10), (0, 0.08, 1.34)),
    "chest": ("spine", (0, 0.08, 1.36), (0, 0.02, 2.00)),
    "neck": ("chest", (0, -0.24, 1.92), (0, -0.36, 1.94)),
    "head": ("neck", (0, -0.36, 1.94), (0, -0.48, 2.24)),
    "eyes": ("head", (0, -0.58, 2.085), (0, -0.68, 2.085)),
    "core": ("chest", (0, 0.00, 1.64), (0, -0.25, 1.64)),
    "stump": ("chest", (-0.30, 0.26, 2.02), (-0.46, 0.50, 2.52)),
}
for _s, _x in ((".L", 1), (".R", -1)):
    BONES["shoulder" + _s] = ("chest", (0.25 * _x, 0.0, 1.94), (0.70 * _x, 0.0, 1.98))
    BONES["upperarm" + _s] = ("shoulder" + _s, (0.80 * _x, 0.0, 1.94), (1.02 * _x, 0.10, 1.34))
    BONES["forearm" + _s] = ("upperarm" + _s, (1.02 * _x, 0.10, 1.34), (1.06 * _x, -0.08, 0.50))
    BONES["hand" + _s] = ("forearm" + _s, (1.06 * _x, -0.08, 0.50), (1.06 * _x, -0.12, 0.05))
    BONES["thigh" + _s] = ("hips", (0.28 * _x, 0.14, 0.90), (0.36 * _x, 0.03, 0.52))
    BONES["shin" + _s] = ("thigh" + _s, (0.36 * _x, 0.03, 0.52), (0.38 * _x, 0.11, 0.16))
    BONES["foot" + _s] = ("shin" + _s, (0.38 * _x, 0.11, 0.16), (0.40 * _x, -0.24, 0.03))
_R, _h = frame(BONES, "hand.R")
_w = lambda *q: tuple(float(v) for v in _h + _R @ np.array(q, float))
BONES["claw1.R"] = ("hand.R", _w(0, 0.03, 0.12), _w(0, 0.12, 0.38))
BONES["claw2.R"] = ("hand.R", _w(0, -0.08, 0.10), _w(0, -0.20, 0.32))


def geometry(m):
    I, rx = np.eye(3), S.rot_xyz
    H = {n: np.array(b[1], float) for n, b in BONES.items()}
    # ---- คานหักพาดบ่า (ก้อนใหญ่สุดเมื่อมองจากหลัง-บน) ปลายขวาขาดเห็นเหล็ก
    h, R, t = (0.68, 0.28, 0.175), rx((4, 5, 3)), np.array((0.02, 0.12, 1.95))
    m.solid(block(h, 0, 11, 0.05, cuts=[((1, -0.25, 0.35), 0.66, 2), ((-1, 0.35, 0.5), 0.66, 2), ((-1, -0.8, -0.2), 0.74, 2), ((0.25, 1, 0.9), 0.36, 2)]), h, R, t, "chest")
    m.add(decal([bar(-0.60, -0.035, 0.60, -0.018, 1)] + dots([(-0.44, 0.06), (0.0, 0.05), (0.42, 0.06)], 0.024) + crack((0.30, 0.17), (0.14, -0.15), 0.035, 21, 5), "+y", h).xform(R, t), "chest")
    m.add(decal(crack((-0.10, -0.28), (0.16, 0.20), 0.055, 22, 6, 0.3) + crack((0.05, 0.02), (0.42, 0.10), 0.035, 23, 5, 0.3), "+z", h).xform(R, t), "chest")
    m.glow(decal(crack((-0.10, -0.28), (0.15, 0.17), 0.022, 22, 6, 0.3, 24) + crack((0.05, 0.02), (0.38, 0.095), 0.012, 23, 5, 0.3, 25), "+z", h, off=0.012).xform(R, t), "chest")
    for y, z, b in ((-0.12, 0.05, 0.02), (0.08, 0.07, 0.10), (0.14, -0.08, -0.05)):
        m.add(rebar([(-0.60, y, z), (-0.84, y + b * 0.4, z + 0.01), (-0.98, y + b, z + 0.10)], 0.018, n=5).xform(R, t), "chest")
    # ---- อกสองก้อนเอนเข้าหากันเป็นปากกรวย กลางเป็นโพรงผลึก
    for x, sd, sl, rr, h in ((0.375, 12, 7, 11, (0.185, 0.30, 0.25)), (-0.385, 13, 0, -13, (0.18, 0.29, 0.24))):
        g = np.sign(x)
        R, t = rx((0, rr, -7 * g)), np.array((x, -0.07, 1.60))
        m.solid(block(h, sl, sd, 0.045, cuts=[((g, -0.7, -0.7), 0.36, 2), ((-g, -1, 0.5 * g), 0.345, 2)]), h, R, t, "chest")
        m.add(decal(dots([(-0.09, 0.13), (0.10, 0.12), (0.0, -0.13)], 0.022) + [bar(-0.17, 0.02, 0.17, 0.036, 1)] + crack((-0.16 * g, 0.02), (0.09 * g, -0.15), 0.04, 24 + sd, 5, 0.3), "-y", h).xform(R, t), "chest")
        m.glow(decal(crack((-0.16 * g, 0.02), (0.05 * g, -0.12), 0.018, 24 + sd, 5, 0.3, 24), "-y", h, off=0.012).xform(R, t), "chest")
    h, R, t = (0.37, 0.12, 0.30), rx((-6, 0, 0)), np.array((0.02, 0.29, 1.60))
    m.solid(block(h, 1, 14, 0.04, taper=1.12, cuts=[((1, 0.1, 0.9), 0.43, 2), ((-1, 0.3, -0.8), 0.42, 2), ((0.9, 0.5, -1), 0.44, 2)]), h, R, t, "chest")
    tp = (1.12, 1.12)
    k = [((-0.04, 0.29), (0.10, -0.25), 0.11, 3, 6), ((0.02, 0.08), (-0.28, -0.06), 0.06, 4, 5), ((0.05, -0.05), (0.28, -0.20), 0.05, 5, 4)]
    m.add(decal(sum((crack(a, b, w, sd, n, 0.32, 5) for a, b, w, sd, n in k), []), "+y", h, tp).xform(R, t), "chest")
    m.glow(decal(sum((crack(a, b, w * 0.42, sd, n, 0.32, 24) for a, b, w, sd, n in k), []), "+y", h, tp, off=0.012).xform(R, t), "chest")
    h = (0.24, 0.23, 0.09)
    m.solid(block(h, 7, 15, 0.035, taper=1.15), h, rx((0, -4, 5)), (0.0, -0.02, 1.33), "chest")
    m.add(S.bbox((0, 0.06, 1.62), (0.25, 0.12, 0.24), 5), "chest")
    for i, (o, d, L, r) in enumerate((((0, 0), (0.02, -1, 0.02), 0.50, 0.105), ((0.07, 0.08), (0.42, -1, 0.42), 0.40, 0.068), ((-0.08, 0.07), (-0.46, -1, 0.52), 0.42, 0.070), ((-0.08, -0.07), (-0.36, -1, -0.45), 0.38, 0.062),
                                      ((0.08, -0.08), (0.40, -1, -0.40), 0.40, 0.066), ((0, 0.13), (0.05, -1, 0.85), 0.34, 0.055), ((0.02, -0.13), (0.05, -1, -0.75), 0.33, 0.052))):
        m.glow(crystal((o[0], 0.0, 1.62 + o[1]), d, L, r, 40 + i), "core")
    m.add(rebar([(0.15, -0.20, 1.86), (0.17, -0.42, 1.80), (0.19, -0.52, 1.60), (0.13, -0.40, 1.40), (0.10, -0.18, 1.33)], 0.021), "chest")
    m.add(rebar([(-0.13, -0.20, 1.86), (-0.17, -0.43, 1.78), (-0.17, -0.50, 1.58), (-0.15, -0.38, 1.40), (-0.10, -0.18, 1.33)], 0.021), "chest")
    m.add(rebar([(-0.02, -0.20, 1.88), (-0.01, -0.47, 1.86), (-0.03, -0.62, 1.93)], 0.019), "chest")
    # ---- ผลึกงอกตามแนวสันหลัง
    for i, (p, d, L, r) in enumerate((((0.20, 0.34, 2.05), (0.35, 0.8, 1.0), 0.46, 0.085), ((0.32, 0.36, 1.96), (0.8, 1.0, 0.6), 0.32, 0.062), ((0.08, 0.38, 1.98), (-0.05, 1.0, 0.75), 0.34, 0.066),
                                      ((0.16, 0.40, 1.80), (0.35, 1.0, 0.25), 0.28, 0.055), ((-0.04, 0.38, 1.70), (-0.3, 1.0, 0.1), 0.22, 0.045))):
        m.glow(crystal(p, d, L, r, 60 + i, 6 if r > 0.06 else 5), "chest")
    # ---- เอวเหล็กเส้น + สะโพก
    for x, y in ((0.15, -0.05), (-0.14, -0.04), (0.13, 0.22), (-0.13, 0.23), (0.0, 0.25)):
        c = rebar([(x * 1.2, y + 0.04, 0.96), (x * 1.25, y, 1.16), (x, y - 0.02, 1.38)], 0.021)
        k = np.clip((c.v[:, 2] - 1.02) / 0.30, 0, 1).astype(F)
        c.w = {"hips": 1 - k, "chest": k}
        m.add(c)
    h = (0.17, 0.15, 0.075)
    m.solid(block(h, 1, 16, 0.03), h, rx((0, 6, 18)), (0.02, 0.08, 1.17), "spine")
    h, tp = (0.35, 0.25, 0.14), (0.80, 0.92)
    m.solid(block(h, 0, 17, 0.045, taper=tp), h, I, (0, 0.13, 0.96), "hips")
    m.add(decal(hazard(0.46, 0.13, 4, (0.03, -0.02), seed=4), "-y", h, tp).xform(I, (0, 0.13, 0.96)), "hips")
    m.add(decal(crack((-0.18, 0.13), (-0.05, -0.12), 0.035, 6, 4) + dots([(0.2, 0.0), (-0.24, -0.02)], 0.024), "+y", h, tp).xform(I, (0, 0.13, 0.96)), "hips")
    # ---- หัวจมบ่า: คิ้วสองก้อนเอียงดุ ร่องตาเรือง ขากรรไกรมีเหล็กเส้นเป็นเขี้ยว
    for g, sd, h in ((1, 21, (0.115, 0.165, 0.070)), (-1, 22, (0.105, 0.160, 0.082))):
        m.solid(block(h, 0 if g > 0 else 7, sd, 0.024), h, rx((-4, -15 * g, 4 * g)), (0.10 * g, -0.43, 2.215 + 0.012 * g), "head")
    m.add(S.bbox((0, -0.43, 2.085), (0.165, 0.145, 0.085), 5), "head")
    h = (0.170, 0.175, 0.065)
    m.solid(block(h, 7, 23, 0.028, taper=1.05, cuts=[((0.9, -1, 0.2), 0.20, 2)]), h, rx((-6, 3, 0)), (0.0, -0.465, 1.955), "head")
    for x, hh in ((-0.135, 0.105), (-0.05, 0.030), (0.03, 0.045), (0.138, 0.080)):
        m.add(rebar([(x, -0.61, 1.98), (x * 1.05, -0.625, 2.02 + hh)], 0.017), "head")
    for q, sl, y in (([(-0.062, 0.014), (-0.052, -0.030), (0.030, -0.036), (0.066, -0.008), (0.066, 0.036), (0.020, 0.026)], 24, -0.592), ([(-0.036, 0.004), (-0.030, -0.018), (0.024, -0.020), (0.040, 0.012)], 26, -0.600)):
        m.glow(S.slab(q, 0.05, sl, "xz", 0, (0.088, y, 2.085)), "eyes")
        m.glow(S.slab([(-x * 0.86, z * 0.86) for x, z in q], 0.05, sl, "xz", 0, (-0.082, y, 2.080)), "eyes")
    # ---- ตอเสาหักเยื้องหลังขวา เหล็กแกนกางเป็นมงกุฎ
    R, t = frame(BONES, "stump")
    ring = [((math.cos(a), math.sin(a), 0), 0.265, 0) for a in np.arange(10) * 2 * math.pi / 10]
    m.add(poly(ring + [((0, 0, -1), 0.16, 0), ((0.55, 0.2, 1), 0.36, 2), ((-0.8, 0.35, 1), 0.40, 2), ((0.05, -0.8, 1), 0.38, 2), ((-0.2, 1, 0.55), 0.42, 2)], 0, 40).xform(R, t), "stump")
    m.proxy.add(S.cone(t, t + R @ np.array([0, 0, 0.3]), 0.25, 0.25), 0.0)
    half = S.rot_xyz((0, 0, 18))
    m.add(S.lathe([(0.27, 0.02), (0.302, 0.03), (0.302, 0.085), (0.27, 0.095)], 1, 10).xform(half).xform(R, t), "stump")
    for i, (L, k1, k2) in enumerate(((0.50, 0.05, 0.10), (0.30, 0.03, 0.02), (0.62, 0.06, 0.24), (0.40, 0.02, -0.06), (0.56, 0.05, 0.12), (0.34, 0.08, 0.20), (0.46, 0.03, 0.04))):
        a = i * 2 * math.pi / 7 + 0.35
        c, q = np.array((math.cos(a), math.sin(a), 0)), 0.19
        m.add(rebar([c * q + (0, 0, 0.24), c * (q + k1) + (0, 0, 0.26 + L * 0.62), c * (q + k1 + k2) + (0, 0, 0.26 + L)], 0.021, n=3).xform(R, t), "stump")
    for i, (o, d, L, r) in enumerate((((0.02, 0.0), (0.1, 0.05, 1), 0.46, 0.10), ((-0.10, 0.06), (-0.55, 0.3, 1), 0.34, 0.066), ((0.08, -0.09), (0.45, -0.5, 1), 0.32, 0.062))):
        m.glow(crystal(t + R @ np.array([o[0], o[1], 0.28]), R @ np.array(d), L, r, 70 + i), "stump")
    # ---- ไหล่: ซ้ายแผ่นพื้นหักพาด ขวาก้อนเสาผลึกงอก
    h = (0.22, 0.27, 0.20)
    m.solid(block(h, 7, 31, 0.045), h, rx((0, 12, 0)), (0.80, 0.02, 1.96), "shoulder.L")
    h, R, t = (0.36, 0.40, 0.07), rx((-8, 27, 10)), np.array((0.88, 0.05, 2.18))
    m.solid(block(h, 0, 32, 0.025, cuts=[((1, 0.9, 0), 0.43, 2), ((0.8, -1, 0), 0.40, 2), ((-0.4, 1, 0), 0.38, 2)]), h, R, t, "shoulder.L")
    m.add(decal(hazard(0.50, 0.20, 4, (-0.04, -0.20), seed=9, wear=0.4) + crack((-0.30, 0.10), (0.12, 0.24), 0.035, 25, 5, 0.3), "+z", h).xform(R, t), "shoulder.L")
    for y, b in ((-0.22, -0.06), (-0.03, 0.0), (0.16, 0.05)):
        m.add(rebar([(0.24, y, 0.0), (0.46, y + b, 0.0), (0.60, y + b * 2, -0.13)], 0.017, n=4).xform(R, t), "shoulder.L")
    m.add(rebar([(0.43, -0.34, 0.012), (0.45, 0.24, 0.012)], 0.015).xform(R, t), "shoulder.L")
    h = (0.23, 0.26, 0.21)
    m.solid(block(h, 0, 33, 0.055, cuts=[((-1, 0.2, 1), 0.27, 2), ((-0.6, -1, 0.6), 0.32, 2)]), h, rx((8, -14, 0)), (-0.80, 0.02, 1.97), "shoulder.R")
    for i, (p, d, L, r) in enumerate((((-0.88, 0.10, 2.10), (-0.7, 0.45, 1), 0.36, 0.064), ((-0.95, 0.06, 2.02), (-1, 0.1, 0.45), 0.27, 0.050), ((-0.80, 0.18, 2.10), (-0.2, 0.9, 0.9), 0.26, 0.050))):
        m.glow(crystal(p, d, L, r, 80 + i, 5), "shoulder.R")
    # ---- แขนซ้าย: เสาเหลี่ยมหัวบานคือค้อน
    R, t = frame(BONES, "upperarm.L")
    h = (0.165, 0.185, 0.22)
    m.solid(block(h, 1, 41, 0.04), h, R, t + R @ np.array([0, 0, 0.31]), "upperarm.L")
    R, t = frame(BONES, "forearm.L")
    for i, (d, L, r) in enumerate((((0.5, 0.5, -1), 0.24, 0.07), ((-0.7, 0.2, -1), 0.22, 0.06), ((0.1, -0.8, -0.8), 0.24, 0.065))):
        m.glow(crystal(t + R @ np.array([0, 0, 0.10]), R @ np.array(d), L, r, 90 + i, 5), "forearm.L")
    h, c = (0.195, 0.20, 0.24), np.array([0, 0, 0.31])
    m.solid(block(h, 7, 42, 0.035), h, R, t + R @ c, "forearm.L")
    for fc, sd in (("+y", 5), ("+x", 6), ("-y", 7), ("-x", 8)):
        m.add(decal(hazard(0.36, 0.16, 3, (0, -0.06), seed=sd, wear=0.35) + [bar(-0.185, 0.115, 0.185, 0.13, 1)], fc, h).xform(R, t + R @ c), "forearm.L")
    h, c = (0.205, 0.21, 0.15), np.array([0, 0, 0.68])
    m.solid(block(h, 0, 43, 0.022, taper=1.62), h, R, t + R @ c, "forearm.L")
    R, t = frame(BONES, "hand.L")
    h, c = (0.37, 0.355, 0.20), np.array([0, 0.0, 0.215])
    m.solid(block(h, 0, 44, 0.055, cuts=[((1, 1, 0.9), 0.46, 2), ((-1, 0.8, -0.3), 0.47, 2)]), h, R, t + R @ c, "hand.L")
    for fc, sd, a, b, dd in (("+y", 12, (-0.10, -0.20), (0.08, 0.19), [(-0.25, 0.02), (0.24, 0.03)]), ("+x", 13, (0.16, 0.20), (-0.05, -0.12), [(-0.21, 0.05), (0.23, -0.05)]), ("-y", 14, (0.0, 0.20), (0.14, -0.16), [(-0.22, 0.0)])):
        m.add(decal(crack(a, b, 0.045, sd, 5) + dots(dd, 0.028), fc, h).xform(R, t + R @ c), "hand.L")
        m.glow(decal(crack(a, b, 0.016, sd, 5, slot=25), fc, h, off=0.012).xform(R, t + R @ c), "hand.L")
    # ---- แขนขวา: เสาเข็มกลมแตก เหล็กแกนเป็นกรงเล็บ
    R, t = frame(BONES, "upperarm.R")
    h = (0.16, 0.175, 0.21)
    m.solid(block(h, 7, 51, 0.045), h, R, t + R @ np.array([0, 0, 0.30]), "upperarm.R")
    R, t = frame(BONES, "forearm.R")
    for i, (d, L, r) in enumerate((((0.6, 0.4, -1), 0.24, 0.07), ((-0.6, 0.3, -1), 0.24, 0.065), ((0.0, -0.8, -0.8), 0.22, 0.06))):
        m.glow(crystal(t + R @ np.array([0, 0, 0.10]), R @ np.array(d), L, r, 94 + i, 5), "forearm.R")
    ring = [((math.cos(a), math.sin(a), 0), 0.235, 0) for a in np.arange(10) * 2 * math.pi / 10]
    m.add(poly(ring + [((0, 0, -1), -0.10, 2), ((0.3, 0.2, -1), -0.06, 2), ((0.45, 0.5, 1), 0.68, 2), ((-0.6, 0.1, 1), 0.66, 2), ((0.2, -0.7, 1), 0.72, 2)], 0, 40).xform(R, t), "forearm.R")
    m.proxy.add(S.cone(t + R @ np.array([0, 0, 0.2]), t + R @ np.array([0, 0, 0.55]), 0.22, 0.22), 0.0)
    for z in (0.19, 0.38):
        m.add(S.lathe([(0.24, z - 0.026), (0.268, z - 0.020), (0.268, z + 0.020), (0.24, z + 0.026)], 1, 10).xform(S.rot_xyz((0, 0, 18))).xform(R, t), "forearm.R")
    m.add(S.pipe([(0.165 * math.cos(a), 0.165 * math.sin(a), 0.78) for a in np.linspace(0, 2 * math.pi, 9)], 0.016, 3, 4, 9, cap=False).xform(R, t), "forearm.R")
    for i in range(6):
        a = i * math.pi / 3 + 0.2
        m.add(rebar([(0.165 * math.cos(a), 0.165 * math.sin(a), 0.52), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.89)], 0.018).xform(R, t), "forearm.R")
    R, t = frame(BONES, "hand.R")
    h, c = (0.175, 0.15, 0.11), np.array([0, 0.0, 0.10])
    m.solid(block(h, 1, 52, 0.04), h, R, t + R @ c, "hand.R")
    m.glow(crystal(t + R @ np.array([0, 0, 0.10]), R[:, 2], 0.24, 0.085, 98, 5), "hand.R")
    for x, L in ((-0.155, 0.92), (-0.05, 1.05), (0.06, 1.0), (0.165, 0.85)):
        m.add(S.pipe([(x, 0.06, 0.04), (x * 1.45, 0.20, 0.17), (x * 1.55, 0.215, 0.38 * L), (x * 1.35, 0.07, 0.60 * L)], (0.031, 0.031, 0.028, 0.005), 3, 5, 6, angle=60).xform(R, t), "claw1.R")
    for x in (-0.10, 0.10):
        m.add(S.pipe([(x, -0.06, 0.04), (x * 1.35, -0.20, 0.14), (x * 1.3, -0.20, 0.32), (x * 0.8, -0.08, 0.47)], (0.031, 0.030, 0.026, 0.005), 3, 5, 6, angle=60).xform(R, t), "claw2.R")
    # ---- ขาสั้นหนา
    for s, x in ((".L", 1), (".R", -1)):
        R, t = frame(BONES, "thigh" + s)
        h = (0.175, 0.205, 0.17)
        m.solid(block(h, 1 if x > 0 else 7, 61 + x, 0.035), h, R, t + R @ np.array([0, 0, 0.20]), "thigh" + s)
        R, t = frame(BONES, "shin" + s)
        h, tp = (0.175, 0.19, 0.155), 1.36
        m.solid(block(h, 0 if x > 0 else 7, 64 + x, 0.03, taper=tp), h, R, t + R @ np.array([0, 0, 0.20]), "shin" + s)
        m.add(decal(dots([(-0.09, 0.02), (0.09, 0.02)], 0.022) + [bar(-0.18, -0.055, 0.18, -0.04, 1)], "+y", h, tp).xform(R, t + R @ np.array([0, 0, 0.20])), "shin" + s)
        f = H["foot" + s]
        h, R, t = (0.24, 0.315, 0.08), rx((0, 0, 6 * x)), (f[0] + 0.01 * x, f[1] - 0.14, 0.08)
        m.solid(block(h, 0, 67 + x, 0.032, taper=(0.9, 0.86)), h, R, t, "foot" + s)
        m.add(decal([bar(-0.012, -0.078, 0.012, 0.06, 5)], "-y", h, (0.9, 0.86)).xform(R, t), "foot" + s)


def foot(q, stride, lift, duty=0.6, toe=26, tl=0.42, ah=0.16):
    """ก้าวของคนตัวหนัก: ปลายเท้าตรึงพื้นจริง ส้นยกหมุนรอบปลายเท้า -> (หน้า, สูงของข้อเท้า เมตร, pitch)"""
    st = A.step(q % 1, stride, lift, duty, toe)
    a = math.radians(st[3])
    return st[1] + tl - tl * math.cos(a) + ah * math.sin(a), st[2] + tl * math.sin(a) + ah * math.cos(a), st[3]


def plant(sd, r, f, s, yaw=0, pitch=0, tl=0.42, ah=0.16):
    """วางเท้า (sd 'r'/'l') ที่ข้อเท้า (r, f) หน่วยท่า  pitch = ยกส้นโดยปลายเท้าไม่ลอยไม่จม"""
    a = math.radians(pitch)
    return {sd + "f": (r, f + (tl - tl * math.cos(a) + ah * math.sin(a)) / s, (tl * math.sin(a) + ah * math.cos(a)) / s), sd + "fr": (yaw, pitch)}


def shake(t, t0, amp=0.02, dur=0.3, f=17):
    """แรงสะเทือนหลังกระแทก"""
    x = (t - t0) / dur
    return 0.0 if x < 0 or x > 1 else amp * (1 - x) ** 2 * math.sin(2 * math.pi * f * (t - t0) + 1.2)


def animate(H, chunks):
    K, s, sin, cos = A.K, H.scale, math.sin, math.cos
    aw = 0.16 / s
    B = A.merge(A.DEFAULT, Rig.EXTRA, hip=(0, -0.10, -0.10), hrot=(0, 16, 0), chest=(0, 26, 0), head=(0, -40, 0),
                rh=(0.62, 0.30, -0.9), lh=(-0.62, 0.30, -0.9), rhw=(1.00, 0.52, 0.62, 1), lhw=(-1.05, 0.58, 0.42, 1), rhr=(6, 0, 0, 1), lhr=(-10, 0, 0, 1), re=(1.0, -0.5, 0.1), le=(-1.0, -0.5, 0.1),
                rf=(0.30, -0.10, aw), lf=(-0.30, 0.10, aw), rfr=(-12, 0), lfr=(12, 0), rk=(0.35, 1, 0), lk=(-0.35, 1, 0))
    beat = lambda p: 1 + 0.10 * max(0, sin(2 * math.pi * p)) ** 6 + 0.06 * max(0, sin(2 * math.pi * p - 0.9)) ** 6
    one = (1, 1, 1)
    open_ = {"@claw1.R": (0, -26, 0), "@claw2.R": (0, 24, 0)}
    shut = {"@claw1.R": (0, 14, 0), "@claw2.R": (0, -14, 0)}
    rest = {"@claw1.R": (0, 0, 0), "@claw2.R": (0, 0, 0), "*core": one, "*eyes": one}

    def idle(p):
        a = 2 * math.pi * p
        return dict(B, hip=(0.012 * cos(a), -0.10, -0.10 - 0.022 * (0.5 + 0.5 * sin(a))), hrot=(1.2 * cos(a), 16, 0.8 * cos(a)), chest=(1.5 * cos(a), 26 - 2.2 * sin(a), 0), head=(4 * sin(a + 0.6), -40 + 2 * sin(a), 2 * cos(a)),
                    rhw=(1.00, 0.52, 0.62 + 0.03 * (0.5 + 0.5 * sin(a - 0.5)), 1),
                    fk={"@claw1.R": (0, -7 - 8 * sin(a - 0.4), 0), "@claw2.R": (0, 6 + 7 * sin(a - 0.4), 0), "*core": (beat(p * 2),)})

    H.func("idle", 2.2, idle)
    STR, DUTY, T = 1.0, 0.62, 1.1

    def move(p):
        a = 2 * math.pi * p
        f1, u1, p1 = foot(p, STR, 0.20, DUTY)
        f2, u2, p2 = foot(p + 0.5, STR, 0.20, DUTY)
        h1, h2 = A.step((p + 0.56) % 1, STR, 0.26, DUTY, 34), A.step((p + 0.06) % 1, STR, 0.24, DUTY, 34)
        sw1, sw2 = h1[2] / 0.26, h2[2] / 0.24
        return dict(B, hip=(0.075 * sin(a), -0.04, -0.13 - 0.05 * cos(2 * a - 1.0)), hrot=(7 * cos(a), 20 + 2.5 * sin(2 * a), 4.5 * sin(a)), chest=(-9 * cos(a), 28 + 3 * sin(2 * a - 0.5), -3 * sin(a)), head=(4 * cos(a), -46 - 4 * sin(2 * a - 0.7), -2 * sin(a)),
                    rf=(0.30, f1 / s - 0.05, u1 / s), rfr=(-10, p1), lf=(-0.30, f2 / s - 0.05, u2 / s), lfr=(10, p2),
                    rhw=(1.00 + 0.05 * sw1, 0.42 + h1[1], 0.60 + h1[2], 1), rhr=(6, 30 * sw1, 0, 1), lhw=(-1.02 - 0.05 * sw2, 0.42 + h2[1], 0.42 + h2[2], 1), lhr=(-8, 26 * sw2, 0, 1),
                    fk={"@claw1.R": (0, 14 * sw1 - 4, 0), "@claw2.R": (0, -12 * sw1, 0)})

    H.func("move", T, move)
    # ทุบสองมือ: ย่อ -> ยืดตัวชูเหนือหัว ค้าง -> ฟาด -> พื้นสะเทือน
    up = dict(hip=(0, -0.10, 0.02), hrot=(0, -10, 0), chest=(0, -22, 0), head=(0, 14, 0), rh=(0.34, -0.06, 1.02), lh=(-0.36, -0.10, 0.98), rhw=(0, 0, 0, 0), lhw=(0, 0, 0, 0), rhr=(0, 0, 0, 0), lhr=(0, 0, 0, 0), re=(1, 0.4, 0.2), le=(-1, 0.4, 0.2), rf=(0.30, -0.22, aw), lf=(-0.30, 0.10, aw))
    H.clip("attack1", [
        K(0, base=B, fk=rest),
        K(0.20, "io", hip=(0, -0.14, -0.20), hrot=(0, 22, 0), chest=(0, 32, 0), head=(0, -44, 0)),
        K(0.62, "out", base=up, fk={**open_, "*core": (1.25,), "*eyes": (1.2,)}),
        K(0.80, "lin", hip=(0, -0.13, 0.04), hrot=(0, -13, 0), chest=(0, -27, 0), rh=(0.36, -0.14, 1.03), lh=(-0.38, -0.18, 0.99), fk={"*core": (1.4,)}),
        K(0.91, "in", hip=(0, 0.16, -0.20), hrot=(0, 30, 0), chest=(0, 30, 0), head=(0, -44, 0), rhw=(0.40, 1.40, 0.62, 1), lhw=(-0.42, 1.42, 0.45, 1), rhr=(0, -16, 0, 1), lhr=(0, -14, 0, 1), re=(1, -0.1, 0.5), le=(-1, -0.1, 0.5), **plant("r", 0.32, -0.30, s, -14, 34), lf=(-0.32, 0.14, aw), fk={**shut, "*core": one, "*eyes": one}),
        K(1.00, "out", hip=(0, 0.18, -0.26), hrot=(0, 34, 0), chest=(0, 36, 0), head=(0, -40, 0)),
        K(1.22, "io", hip=(0, 0.15, -0.21), hrot=(0, 30, 0), chest=(0, 32, 0), head=(0, -48, 0)),
        K(1.75, "io", base=B, fk=rest),
    ], over=lambda p, c: dict(c, hip=(c["hip"][0], c["hip"][1], c["hip"][2] + shake(p * 1.75, 0.91, 0.035))))
    # กวาดกรงเล็บ: บิดตัวไปขวาจนสุด -> เหวี่ยงแนวนอน -> ตัวหมุนตาม
    H.clip("attack2", [
        K(0, base=B, fk=rest),
        K(0.52, "out", hip=(0.10, -0.16, -0.12), hrot=(-34, 10, 6), chest=(-44, 14, 6), head=(62, -24, 0), rhw=(1.05, -0.62, 1.75, 1), rhr=(0, 0, 0, 0), re=(0.6, -1, 0.6), rf=(0.34, -0.24, aw), rfr=(-40, 0), lhw=(-0.86, 0.80, 0.42, 1), fk=open_),
        K(0.68, "lin", hrot=(-37, 10, 7), chest=(-48, 13, 7), rhw=(0.98, -0.74, 1.82, 1)),
        K(0.74, "in", hip=(0.02, 0.06, -0.16), hrot=(-6, 18, 0), chest=(-6, 22, 0), head=(10, -34, 0), rhw=(1.62, 0.95, 1.30, 1), re=(0.6, 0.2, -1)),
        K(0.80, "lin", hip=(-0.06, 0.12, -0.18), hrot=(18, 20, -5), chest=(30, 24, -6), head=(-34, -38, 0), rhw=(0.30, 1.80, 1.12, 1), re=(0.4, 0.7, -0.9), **plant("r", 0.34, -0.12, s, 6, 28), fk=shut),
        K(0.92, "out", hip=(-0.10, 0.10, -0.17), hrot=(27, 20, -7), chest=(44, 24, -8), head=(-54, -38, 0), rhw=(-0.98, 1.42, 1.10, 1), lhw=(-1.04, 0.52, 0.42, 1)),
        K(1.10, "io", hrot=(25, 19, -6), chest=(40, 24, -7), rhw=(-0.92, 1.40, 1.02, 1)),
        K(1.36, "io", hrot=(8, 18, 0), chest=(12, 26, 0), head=(-18, -40, 0), rhw=(0.60, 0.98, 0.86, 1)),
        K(1.62, "io", base=B, fk=rest),
    ])
    # คลื่นดิน: ชูหัวเสาข้างเดียวเหนือบ่า -> ตอกลงพื้น -> ไถไปข้างหน้าส่งแรง
    H.clip("attack3", [
        K(0, base=B, fk=rest),
        K(0.22, "io", hip=(-0.05, -0.12, -0.18), hrot=(8, 20, -3), chest=(10, 30, -4), head=(-14, -42, 0)),
        K(0.64, "out", hip=(0.14, -0.20, -0.06), hrot=(26, 2, 10), chest=(34, -4, 14), head=(-52, -10, -8), lh=(-0.56, -0.34, 0.92), lhw=(0, 0, 0, 0), lhr=(0, 0, 0, 0), le=(-1, 0.1, 0.3), rhw=(1.02, 0.60, 0.60, 1), lf=(-0.32, -0.18, aw), fk={"*core": (1.3,), "*eyes": (1.2,)}),
        K(0.78, "lin", hip=(0.15, -0.22, -0.05), chest=(37, -6, 15), lh=(-0.56, -0.40, 0.92)),
        K(0.88, "in", hip=(-0.06, 0.14, -0.28), hrot=(-14, 32, -4), chest=(-24, 38, -6), head=(30, -46, 0), lhw=(-0.24, 1.06, 0.36, 1), lhr=(0, -4, 0, 1), rhw=(1.04, 0.20, 0.66, 1), **plant("l", -0.32, -0.20, s, 12, 26), fk={"*core": (1.55,), "*eyes": one}),
        K(1.04, "out", hip=(-0.06, 0.28, -0.30), hrot=(-20, 36, -5), chest=(-30, 40, -6), lhw=(-0.16, 1.52, 0.46, 1), lhr=(0, -30, 0, 1), **plant("l", -0.32, -0.20, s, 12, 40), **plant("r", 0.32, 0.02, s, -12, 0), fk={"*core": (1.1,)}),
        K(1.22, "io", hrot=(-19, 34, -5), chest=(-28, 39, -6), fk={"*core": one}),
        K(1.78, "io", base=B, fk=rest),
    ], over=lambda p, c: dict(c, hip=(c["hip"][0], c["hip"][1], c["hip"][2] + shake(p * 1.78, 0.88, 0.03))))
    H.clip("hit", [K(0, base=B, fk=rest), K(0.08, "out", hip=(0.03, -0.20, -0.14), hrot=(-9, 4, 4), chest=(-14, 8, 6), head=(16, -10, -8), rhw=(1.06, 0.44, 0.76, 1), lhw=(-1.06, 0.56, 0.44, 1), fk={**open_, "*core": (0.7,), "*eyes": (0.6,)}), K(0.37, "io", base=B, fk=rest)])
    # แตกเป็นกองหิน (ตาย) / กองหินประกอบร่าง (เกิด)
    spots, delay = {}, {}
    for n, x, y, rot, z, d in (("foot.L", 0.46, -0.26, (12, 0, 0), 0, 0.45), ("foot.R", -0.42, 0.16, (-24, 0, 0), 0, 0.43), ("shin.L", 0.60, 0.34, (30, 82, 0), 0, 0.40), ("shin.R", -0.78, -0.20, (-20, 0, 86), 0, 0.38),
                               ("thigh.L", 0.22, 0.74, (70, 88, 0), 0, 0.34), ("thigh.R", -0.28, 0.78, (-40, 0, 80), 0, 0.33), ("hips", 0.10, 0.34, (24, 12, 0), 0.0, 0.26), ("spine", 0.44, -0.72, (50, 0, 30), 0, 0.22),
                               ("chest", 0.0, 0.0, (10, 78, 4), 0.02, 0.18), ("stump", -0.72, 0.72, (30, 88, 0), 0, 0.08), ("head", 0.10, -1.02, (28, -10, 24), 0, 0.05), ("shoulder.L", 0.98, 0.10, (-20, 0, 12), 0, 0.12),
                               ("shoulder.R", -0.96, 0.24, (30, 0, -18), 0, 0.12), ("upperarm.L", 1.20, 0.50, (40, 86, 0), 0, 0.10), ("upperarm.R", -1.22, -0.12, (-60, 0, 84), 0, 0.10), ("forearm.L", 1.02, -0.52, (-60, 84, 0), 0, 0.05),
                               ("forearm.R", -0.98, -0.72, (56, 84, 0), 0, 0.05), ("hand.L", 0.68, -1.12, (22, 0, 10), 0, 0.0), ("hand.R", -0.52, -1.20, (140, 80, 0), 0, 0.0)):
        spots[n], delay[n] = (x, y, rot, z), d
    H.rubble(chunks, spots, delay)
    H.clip("death", [K(0, base=B, fk=rest),
                     K(0.18, "out", hip=(0, -0.14, 0.0), hrot=(4, 0, 0), chest=(6, -4, 4), head=(-8, 10, 8), rh=(0.80, 0.10, -0.55), lh=(-0.80, 0.10, -0.55), rhw=(1.1, 0.4, 0.8, 0.4), lhw=(-1.1, 0.4, 0.6, 0.4), fk={**open_, "*core": (1.7,), "*eyes": (1.4,)}),
                     K(0.30, "in", rub=(0.12,), fk={**rest, "*core": (0.5,), "*eyes": (0.3,)}), K(0.50, "lin", rub=(0.45,), fk={"*core": (0.02,), "*eyes": (0.02,)}), K(1.02, "lin", rub=(1.0,)), K(1.14, "lin", rub=(1.0,))])
    H.clip("spawn", [K(0, base=B, hip=(0, -0.10, -0.16), rub=(1.0,), fk={**rest, "*core": (0.02,), "*eyes": (0.02,)}), K(0.10, "in", rub=(0.90,)), K(0.60, "io", rub=(0.10,), fk={"*core": (0.6,)}),
                     K(0.76, "out", rub=(0.0,), hip=(0, -0.10, 0.0), hrot=(0, 2, 0), chest=(0, 2, 0), head=(0, -6, 0), rhw=(1.12, 0.40, 0.86, 1), lhw=(-1.12, 0.42, 0.66, 1), fk={**open_, "*core": (1.5,), "*eyes": (1.5,)}), K(1.10, "io", base=B, fk=rest)],
           over=lambda p, c: dict(c, hip=(c["hip"][0] + 0.012 * sin(p * 95) * c["rub"][0], c["hip"][1], c["hip"][2])))
    return STR / (DUTY * T)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = Model(NAME, PAL, ao=0.62, ao_scale=1.7)
    geometry(m)
    m.ground_shade(0.0, 1.5, 0.72)
    ob = m.build(rig)
    H = Rig(rig)
    speed = animate(H, m.chunks)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=2.7, radius=0.95, eye=1.75, walkSpeed=round(speed, 2), attacks=dict(
        attack1=dict(dur=1.75, hit=[0.91], shape="slam", fwd=1.5, range=2.2), attack2=dict(dur=1.62, hit=[0.77], shape="arc", range=2.9, arc=170),
        attack3=dict(dur=1.78, hit=[0.90], shape="line", range=9.0, width=1.7))))
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


if __name__ == "__main__":
    build()
