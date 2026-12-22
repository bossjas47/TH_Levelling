"""ผู้โดยสารตกค้าง (แรงค์ D) - คนที่ยังรอรถไฟเที่ยวสุดท้าย สูทยังคาไม้แขวน มือซ้ายกำห่วงโหนที่ไม่ได้ห้อยจากอะไรเลย
หน้ากากกระเบื้องร้าวมีแสงรอด มือขวาถือร่มดำยาวใช้แทงเหมือนดาบ และกางออกเป็นใบเลื่อย

ครึ่งบนของไฟล์ = ตัวช่วยของเกต D ที่ lampbat / railguard / stationmaster นำไปใช้ต่อ
  Live   มิกซ์อินแอนิเมชัน: ผ้าและโซ่แกว่งตามแรงเหวี่ยงจริง, จับอาวุธสองมือ, ตรึงปลายอาวุธ, ช่องหมุนพิเศษ, จมพื้น
  cloth / shards / extrude / grab   ผ้าหนาสองด้าน, แผ่นกระเบื้องแตก, เหล็กรูปพรรณ, มือกำด้าม"""
import math
import os
import sys

import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import humanoid as HU  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

TAU = 2 * math.pi


# ================================================================ ตัวช่วยแอนิเมชัน
class Sway:
    """กลุ่มโซ่กระดูกยาวเท่ากัน (ชายผ้า โซ่ เนกไท) ที่แกว่งเอง: แรงโน้มถ่วง + ลม + สปริงกลับรูปเดิม + ชนแคปซูลลำตัว
    chains = [[โคน..ปลาย], ...]  freq = ความแข็ง (เรเดียน/วิ) ค่าเดียวหรือไล่จากโคนไปปลาย  drag = แรงต้านอากาศ
    caps = [(กระดูกA, จุดA, กระดูกB, จุดB, รัศมี)] จุดเป็นพิกัดท่าพัก   link = ยึดระยะห่างระหว่างโซ่ข้างเคียง   limit = เบนจากรูปเดิมได้กี่องศา"""

    def __init__(self, chains, freq=4.0, drag=2.0, grav=9.8, caps=(), floor=0.02, wind=1.0, link=False, ring=False, limit=None):
        self.ch, self.drag, self.grav, self.caps, self.floor, self.wind, self.link, self.ring = chains, drag, grav, list(caps), floor, wind, link, ring
        self.limit = math.cos(math.radians(limit)) if limit else None
        n = len(chains[0])
        self.freq = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(freq)), freq) if hasattr(freq, "__len__") else np.full(n, float(freq))

    def run(self, act, W, loop, wind, grav, floor, sub=4):
        rg = act.rig
        h0 = np.array([[rg.head(b) for b in c] for c in self.ch])
        rv = np.array([[rg.tail(b) for b in c] for c in self.ch]) - h0
        L = np.linalg.norm(rv, axis=-1, keepdims=True)
        par = [act.parent[c[0]] for c in self.ch]
        nf, nC, nL = len(W), len(self.ch), len(self.ch[0])
        An = np.array([[P[p] + D[p] @ (h0[i, 0] - rg.head(p)) for i, p in enumerate(par)] for D, P in W])
        Dp = np.array([[D[p] for p in par] for D, P in W])
        Cp = np.array([[[P[a] + D[a] @ (np.asarray(pa, float) - rg.head(a)), P[b] + D[b] @ (np.asarray(pb, float) - rg.head(b))] for a, pa, b, pb, _ in self.caps] for D, P in W]) if self.caps else None
        rad = [c[4] for c in self.caps]
        dt = 1.0 / A.FPS / sub
        al = np.clip((self.freq * dt) ** 2, 0, 1)
        g = np.array([0, 0, -self.grav * grav]) + 0.0
        wv = A._rfu(wind) * self.wind
        gap = np.linalg.norm(np.roll(h0 + rv, -1, 0) - (h0 + rv), axis=-1, keepdims=True)
        seq = [i % (nf - 1) for i in range((nf - 1) * 5 + 1)] if loop else [0] * 36 + list(range(nf))
        x = np.zeros((nC, nL, 3))
        prev = An[seq[0]]
        for l in range(nL):
            x[:, l] = prev + np.einsum("nij,nj->ni", Dp[seq[0]], rv[:, l])
            prev = x[:, l]
        xp = x.copy()
        rec = [x.copy()]
        for a, b in zip(seq[:-1], seq[1:]):
            for s in range(1, sub + 1):
                t = s / sub
                an, dp = An[a] * (1 - t) + An[b] * t, Dp[a] * (1 - t) + Dp[b] * t
                cp = Cp[a] * (1 - t) + Cp[b] * t if Cp is not None else None
                v = x - xp
                xn = x + v * max(0.0, 1 - self.drag * dt) + (g + self.drag * wv) * dt * dt
                xp, x = x, xn
                prev = an
                for l in range(nL):
                    y = x[:, l]
                    rig_ = np.einsum("nij,nj->ni", dp, rv[:, l])
                    y = y + (prev + rig_ - y) * al[l]
                    if self.limit is not None:
                        t0, d0 = A_unit(rig_), A_unit(y - prev)
                        co = (t0 * d0).sum(1, keepdims=True)
                        sd = A_unit(d0 - t0 * co)
                        y = np.where(co < self.limit, prev + (t0 * self.limit + sd * math.sqrt(1 - self.limit ** 2)) * L[:, l], y)
                    y = prev + (y - prev) * (L[:, l] / np.maximum(np.linalg.norm(y - prev, axis=-1, keepdims=True), 1e-9))
                    if self.link and nC > 1:
                        d = np.roll(y, -1, 0) - y
                        m = np.linalg.norm(d, axis=-1, keepdims=True)
                        c = d * (np.clip(m, gap[:, l] * 0.72, gap[:, l] * 1.30) / np.maximum(m, 1e-9) - 1) * 0.5
                        if not self.ring:
                            c[-1] = 0
                        y = y - c + np.roll(c, 1, 0)
                    if cp is not None:
                        for k in range(len(rad)):
                            p0, ab = cp[k, 0], cp[k, 1] - cp[k, 0]
                            for w in (0.5, 1.0):
                                q = prev * (1 - w) + y * w
                                u = np.clip(((q - p0) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)[:, None]
                                d = q - (p0 + ab * u)
                                m = np.linalg.norm(d, axis=-1, keepdims=True)
                                y = y + d / np.maximum(m, 1e-9) * np.maximum(rad[k] - m, 0) / w
                    if floor and self.floor is not None:
                        y = np.concatenate([y[:, :2], np.maximum(y[:, 2:], self.floor)], 1)
                    y = prev + (y - prev) * (L[:, l] / np.maximum(np.linalg.norm(y - prev, axis=-1, keepdims=True), 1e-9))
                    x[:, l] = y
                    prev = y
            rec.append(x.copy())
        rec = rec[-nf:]
        if loop:
            rec[-1] = rec[0]
        out = []
        for f in range(nf):
            o = {}
            for i, c in enumerate(self.ch):
                D, q = Dp[f, i], An[f, i]
                for l, b in enumerate(c):
                    Dn = A._align(A._n(D @ rv[i, l]), A._n(rec[f][i, l] - q)) @ D
                    o[b] = (D, Dn)
                    D, q = Dn, rec[f][i, l]
            out.append(o)
        return out


class Live:
    """มิกซ์อินวางหน้า A.Humanoid หรือ A.Beast   ช่องท่าทางเพิ่มจากของเดิม
      two  (น้ำหนัก 0..1, ระยะตามด้าม ม.)   มือซ้ายเลื่อนไปจับด้ามอาวุธของมือขวา (+ = ไปทางปลาย)
      tip  (น้ำหนัก, r, f, u, ความยาว ม.)    ตรึงปลายอาวุธมือขวาไว้ที่จุดนี้ (ไม้เท้า ดาบปักพื้น)
      sink (เมตร,)                         จมทั้งตัวรวมเท้าลงใต้พื้น
      ชื่อช่องใน drive                      หมุนกระดูกพิเศษรอบแกนที่กำหนด {ช่อง: [(กระดูก, แกน, องศาต่อหนึ่งหน่วย)]}
    clip/func รับ wind=(ขวา,หน้า,บน) ม./วิ  grav=ตัวคูณ (หรือ dict ลำดับกลุ่ม -> ตัวคูณ)  floor=ผ้าชนพื้นไหม"""

    def setup(self, sways=(), drive=None):
        self.sways, self.drive = list(sways), dict(drive or {})
        self.zero = {k: (0.0,) for k in self.drive}
        self.zero.update(two=(0.0, 0.0), tip=(0.0, 0.0, 0.0, 0.0, 1.0), sink=(0.0,))
        self.parent = {n: b[0] for n, b in self.rig.bones.items()}
        self._opt = {}
        if "foot.L" in self.rig.bones:
            self.ank = self.rig.head("foot.L")[2] / self.scale
            self.ball = abs(self.rig.tail("foot.L")[1] - self.rig.head("foot.L")[1]) / self.scale * 0.86
        return self

    # ---- ตำแหน่งจริงของกระดูกหลังแก้ท่า
    def world(self, B, loc):
        rg, D, P = self.rig, {}, {}
        for n in self.order:
            p, R0 = self.parent[n], rg.rest[n]
            l = loc.get(n) if isinstance(loc, dict) else (loc if n == "hips" else None)
            q = rg.head(n) - (rg.head(p) if p else 0)
            if l is not None:
                q = q + R0 @ np.asarray(l, float)
            Dp = D[p] if p else np.eye(3)
            P[n] = Dp @ q + (P[p] if p else 0)
            D[n] = Dp @ R0 @ B[n] @ R0.T
        return D, P

    def solve(self, c, fk=None):
        c = {**self.zero, **c}
        s = self.scale
        k = float(np.ravel(c["sink"])[0])
        if k and "rf" in c:
            for q in ("hip", "rf", "lf"):
                c[q] = tuple(np.asarray(c[q], float) - (0, 0, k / s))
        if "rfr" in c:                                  # มุมเท้าเป็นค่าสัมบูรณ์ ไม่บิดตามสะโพก
            for q in ("rfr", "lfr"):
                c[q] = (c[q][0] - c["hrot"][0] * 0.5, c[q][1])
        tip, two = np.asarray(c["tip"], float), np.asarray(c["two"], float)
        if tip[0] > 0.01:
            c["rh"], c["rw"] = self._aim(c, fk, tip, k)
        if two[0] > 0.01:
            lh0 = np.asarray(c["lh"], float)
            lh, lw = lh0, c["lw"]
            g0 = A._n(self.rig.tail("grip.R") - self.rig.head("grip.R"))
            for _ in range(5):
                D, P = self.world(*super().solve({**c, "lh": lh, "lw": lw}, fk))
                ax = D["grip.R"] @ g0
                lh = lh + A._rfu(D["chest"].T @ (P["grip.R"] + ax * two[1] - P["grip.L"])) / s
                lw = A._rfu(D["chest"].T @ ax)
            c["lh"] = lh0 + (lh - lh0) * two[0]
            c["lw"] = lw if c["lw"] is None else A._n(np.asarray(c["lw"], float) * (1 - two[0]) + lw * two[0])
        B, loc = super().solve(c, fk)
        for ch, li in self.drive.items():
            v = float(np.ravel(c[ch])[0])
            for b, ax, deg in li:
                R0 = self.rig.rest[b]
                B[b] = B[b] @ R0.T @ A._R(A._n(ax), deg * v) @ R0
        return B, loc

    def _aim(self, c, fk, tip, sunk=0.0):
        s = self.scale
        rh0, rw0 = np.asarray(c["rh"], float), np.asarray(c["rw"], float)
        T = A._rfu(tip[1:4]) * s - (0, 0, sunk)
        rh, rw = rh0, rw0
        for _ in range(4):
            D, P = self.world(*super().solve({**c, "rh": rh, "rw": rw}, fk))
            d = T - P["grip.R"]
            m = np.linalg.norm(d)
            rw = A._rfu(D["chest"].T @ (d / m))
            rh = rh + A._rfu(D["chest"].T @ (d / m * (m - tip[4]))) / s
        return rh0 + (rh - rh0) * tip[0], A._n(rw0 * (1 - tip[0]) + rw * tip[0])

    def freeze(self, c):
        """แปลงท่าที่ตรึงปลายอาวุธ (tip) เป็นค่ามือ/ทิศจริง ใช้เป็นท่าเริ่ม-จบของคลิปอื่นให้ต่อกันสนิท"""
        c = {**A.DEFAULT, **{k: v for k, v in c.items() if k not in self.drive}}
        q = {**c, "rfr": (c["rfr"][0] - c["hrot"][0] * 0.5, c["rfr"][1]), "lfr": (c["lfr"][0] - c["hrot"][0] * 0.5, c["lfr"][1])}
        rh, rw = self._aim(q, None, np.asarray(c["tip"], float))
        return {**c, "rh": tuple(rh), "rw": tuple(rw), "tip": (0.0,) + tuple(c["tip"][1:])}

    # ---- เท้าเหยียบพื้นพอดี
    def foot(self, r, f, yaw=0.0, pitch=0.0, lift=0.0):
        """ตำแหน่งข้อเท้า + มุม  pitch+ = เขย่งส้นหมุนรอบปลายเท้า   pitch- = ส้นแตะพื้น ปลายเท้าเชิด"""
        a, h = math.radians(pitch), self.ank
        b = self.ball if pitch >= 0 else -self.ball * 0.42
        df = b - b * math.cos(a) + h * math.sin(a)
        y = math.radians(yaw)
        return (r - df * math.sin(y), f + df * math.cos(y), b * math.sin(a) + h * math.cos(a) + lift), (yaw, pitch)

    def feet(self, r=None, l=None):
        o = {}
        if r:
            o["rf"], o["rfr"] = self.foot(*r)
        if l:
            o["lf"], o["lfr"] = self.foot(*l)
        return o

    def gaitfoot(self, q, stride, lift, duty, r, yaw=0.0, toe=38.0, heel=16.0):
        """เท้าหนึ่งรอบก้าว q 0..1: ลงส้น -> เหยียบเต็ม (ความเร็วคงที่ เท้าไม่ลื่น) -> ถีบปลายเท้า -> เหวี่ยง   stride เป็นเมตรจริง"""
        q %= 1.0
        st = stride / self.scale
        if q < duty:
            x = q / duty
            p = -heel * max(0.0, 1 - x / 0.16) + toe * max(0.0, (x - 0.62) / 0.38) ** 1.6
            return self.foot(r, st * (0.5 - x), yaw, p)
        x = (q - duty) / (1 - duty)
        e = x * x * (3 - 2 * x)
        p = toe * (1 - x) ** 1.4 * (1 + 0.5 * math.sin(math.pi * min(1, x * 2))) - heel * x ** 2
        return self.foot(r, st * (-0.5 + e), yaw, p, lift / self.scale * math.sin(math.pi * x) ** 0.9)

    # ---- คลิป
    def clip(self, name, keys, loop=False, over=None, **opt):
        t, e, d, fk = keys[0]
        keys = [(t, e, {**self.zero, **d}, fk)] + list(keys[1:])
        self._opt = dict(loop=loop, **opt)
        if over and not isinstance(self, A.Beast):
            self._opt["over"] = over
            return super().clip(name, keys, loop)
        return super().clip(name, keys, loop, over) if over else super().clip(name, keys, loop)

    def func(self, name, dur, fn, loop=True, **opt):
        self._opt = dict(loop=loop, **opt)
        return super().func(name, dur, lambda p: {**self.zero, **fn(p)}, loop)

    def bake(self, name, frames):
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
            for n, v in (loc if isinstance(loc, dict) else {"hips": loc}).items():
                locs.setdefault(n, []).append(v)
        act = A.write_action(self.rig.obj, name, quats, locs)
        self.actions.append(act)
        return act


def pose(*ds, **kw):
    """A.merge + ช่องตัวใหญ่ RH LH RW LW RE LE RA LA (แขน) RK LK (เข่า) = บอกในแกนโลก ไม่ต้องคิดว่าอก/สะโพกหันไปทางไหน"""
    o = A.merge(A.DEFAULT, *ds, **kw)
    half = A.ypr(*[x * 0.5 for x in o["chest"]])
    Dc = A.ypr(*o["hrot"]) @ half @ half
    for k in ("RH", "LH", "RW", "LW", "RE", "LE", "RA", "LA"):
        if k in o:
            v = o.pop(k)
            o[k.lower()] = None if v is None else tuple(A._rfu(Dc.T @ A._rfu(v)))
    for k in ("RK", "LK"):
        if k in o:
            o[k.lower()] = tuple(A._rfu(A.ypr(*o["hrot"]).T @ A._rfu(o.pop(k))))
    return o


class Walker(Live, A.Humanoid):
    pass


class Flyer(Live, A.Beast):
    pass


# ================================================================ ตัวช่วยงานปั้น
def cloth(P, nu, nv, thick, slot, back=None, W=None, angle=None, drop=(), flip=False):
    """ผืนผ้าสองด้านขอบคม จากฟังก์ชัน P(u, v)->(x,y,z)  u = ข้ามผืน v = ลงล่าง (0..1)  ด้านหน้า = ด้านที่ du x dv ชี้ออก
    back = ช่องสีด้านใน   W(u, v)-> dict น้ำหนักกระดูก   drop = ช่องตาราง (i, j) ที่ขาดหาย   flip = กลับด้านหน้า-หลัง
    สองผืนต้องตัดสามเหลี่ยมทแยงเดียวกัน และขอบห่างกันเกิน 0.5 มม. (เกมเฉลี่ย normal ของจุดที่ซ้อนกัน) ไม่งั้นเส้นขอบจะทะลุผ้าบาง"""
    G = np.array([[P(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)], S.F)
    m = nu + 1
    V = G.reshape(-1, 3)
    cells = [(i, j) for j in range(nv) for i in range(nu) if (i, j) not in drop]
    F0 = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for i, j in cells]
    if flip:
        F0 = [tuple(reversed(f)) for f in F0]
    N = S._vnormals(V, F0).astype(float)
    cnt, use, out = {}, np.zeros(len(V), int), np.zeros((len(V), 3))
    for f in F0:
        for k in range(4):
            cnt[tuple(sorted((f[k], f[(k + 1) % 4])))] = cnt.get(tuple(sorted((f[k], f[(k + 1) % 4]))), 0) + 1
            use[f[k]] += 1
    for f in F0:
        c = V[list(f)].mean(0)
        for k in range(4):
            a, b = f[k], f[(k + 1) % 4]
            if cnt[tuple(sorted((a, b)))] == 1:
                o = A_unit((V[a] + V[b]) / 2 - c)
                out[a] += o
                out[b] += o
    out = A_unit(out - N * (out * N).sum(1, keepdims=True)) * (np.linalg.norm(out, axis=1, keepdims=True) > 1e-6)
    off = N * np.where(use == 4, thick * 0.5, min(thick * 0.5, 0.0016))[:, None]
    n = len(V)
    V2, N2 = np.concatenate([V + off, V - off]), A_unit(np.concatenate([N + out * 0.42, -N + out * 0.42]))
    T0 = []
    for a, b, c, d in F0:                                    # ทแยงเส้นสั้น ใช้ร่วมกันทั้งสองผืน
        T0 += [(a, b, c), (a, c, d)] if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]) else [(a, b, d), (b, c, d)]
    F = T0 + [tuple(k + n for k in reversed(f)) for f in T0]
    fs = [slot] * len(T0) + [back if back is not None else slot] * len(T0)
    w = None
    if W:
        w = {}
        for k, (u, v) in enumerate([(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]):
            for bn, a in W(u, v).items():
                w.setdefault(bn, np.zeros(n * 2, S.F))[[k, k + n]] = a
    ch = S.Chunk(V2, F, slot, None, angle or 55, weights=w, fslot=fs)
    ch.n = N2.astype(S.F)
    return compact(ch)


def spike(p, d, r, slot, n=4, up=(0.3, 0.2, 1)):
    """หนาม/ฟัน/เล็บ: กรวย n เหลี่ยม ไม่ปิดฐาน (ฐานจมอยู่ในตัว)  d = เวกเตอร์ความยาว"""
    p, d = np.asarray(p, float), np.asarray(d, float)
    R = S.basis_from_dir(d, up)
    V = [p + R @ np.array([r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), 0]) for i in range(n)] + [p + d]
    return S.Chunk(V, [(i, (i + 1) % n, n) for i in range(n)], slot, None, 30)


def fill2d(outline, step, holes=()):
    """สามเหลี่ยมเต็มพื้นที่รูปปิด 2 มิติ พร้อมจุดภายในห่างกัน step (ผิวโค้งตามได้) -> (จุด, หน้า, จำนวนจุดขอบ)"""
    def cut(o):
        r = []
        for a, b in zip(o, list(o[1:]) + [o[0]]):
            n = max(1, int(math.ceil(math.dist(a, b) / step)))
            r += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
        return r

    def inside(p, o):
        c = False
        for a, b in zip(o, list(o[1:]) + [o[0]]):
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
                c = not c
        return c

    def far(p, o):
        for a, b in zip(o, list(o[1:]) + [o[0]]):
            d = (b[0] - a[0], b[1] - a[1])
            t = min(max(((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / max(d[0] ** 2 + d[1] ** 2, 1e-12), 0), 1)
            if math.dist(p, (a[0] + d[0] * t, a[1] + d[1] * t)) < step * 0.45:
                return False
        return True

    loops = [cut(outline)] + [cut(h) for h in holes]
    pts = [p for l in loops for p in l]
    nb = len(pts)
    faces, k = [], 0
    for l in loops:
        faces.append(list(range(k, k + len(l))))
        k += len(l)
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    row, y = 0, min(ys) + step * 0.6
    while y < max(ys):
        x = min(xs) + step * (0.5 if row % 2 else 1.0)
        while x < max(xs):
            if inside((x, y), outline) and far((x, y), outline) and all(not inside((x, y), h) and far((x, y), h) for h in holes):
                pts.append((x, y))
            x += step
        y += step * 0.87
        row += 1
    r = delaunay_2d_cdt([Vector(p) for p in pts], [], faces, 5 if holes else 1, 1e-6)
    V = [(v.x, v.y) for v in r[0]]
    T = []
    for f in r[2]:
        a = sum(V[f[i]][0] * V[f[(i + 1) % len(f)]][1] - V[f[(i + 1) % len(f)]][0] * V[f[i]][1] for i in range(len(f)))
        T.append(tuple(f) if a > 0 else tuple(reversed(f)))
    return V, T, nb


def rimmed(V2, T, front, back, slot, edge=None, angle=40, closed=True):
    """ปิดความหนา: หน้า = front(x, z) หลัง = back(x, z) ของตาข่าย 2 มิติ (xz วนทวนเข็ม = หันหน้า -Y)   closed=False ไม่สร้างหน้าหลังที่มองไม่เห็น"""
    n = len(V2)
    V = [front(*p) for p in V2] + [back(*p) for p in V2]
    F = [tuple(f) for f in T] + ([tuple(i + n for i in reversed(f)) for f in T] if closed else [])
    cnt = {}
    for f in T:
        for i in range(len(f)):
            a, b = f[i], f[(i + 1) % len(f)]
            cnt[(a, b)] = cnt.get((a, b), 0) + 1
    rim = [(b, a, a + n, b + n) for (a, b) in cnt if (b, a) not in cnt]
    return compact(S.Chunk(V, F + rim, slot, None, angle, fslot=[slot] * len(F) + [slot if edge is None else edge] * len(rim)))


def compact(ch):
    """ตัดจุดที่ไม่มีหน้าใช้"""
    keep = np.unique(np.concatenate([np.asarray(f) for f in ch.f]))
    if len(keep) < len(ch.v):
        re = np.full(len(ch.v), -1)
        re[keep] = np.arange(len(keep))
        ch.v, ch.c, ch.f = ch.v[keep], ch.c[keep], [tuple(int(re[k]) for k in f) for f in ch.f]
        ch.n = ch.n[keep] if ch.n is not None else None
        ch.w = {b: a[keep] for b, a in ch.w.items()} if ch.w else ch.w
    return ch


def ribbon(pts, width, thick, slot, side, n=None, taper=(1, 1), bones=None):
    """แถบแบนสี่ด้าน (สายสะพาย ปอยผม สายหนัง) เบากว่า S.strand"""
    P = S.catmull(pts, n or len(pts))
    n = len(P)
    T = A_unit(np.gradient(P, axis=0))
    tp = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper)
    V, sd = [], np.asarray(side, float)
    for i in range(n):
        s_ = A_unit(sd - T[i] * float(sd @ T[i]))
        u = np.cross(T[i], s_)
        w, h = s_ * width * max(tp[i], 0.02) / 2, u * thick * (0.4 + 0.6 * tp[i]) / 2
        V += [P[i] - w - h * 0.4, P[i] - w * 0.2 + h, P[i] + w - h * 0.4, P[i] - h]
    F = [(r * 4 + i, r * 4 + (i + 1) % 4, (r + 1) * 4 + (i + 1) % 4, (r + 1) * 4 + i) for r in range(n - 1) for i in range(4)]
    ch = S._orient(S.Chunk(V, F + [(3, 2, 1, 0), tuple((n - 1) * 4 + i for i in range(4))], slot, None, 50))
    if bones:
        ch.w = S._chain_weights(np.repeat(np.linspace(0, 1, n), 4), bones)
    return ch


def inset(o, d):
    """หดเส้นรอบรูปเข้าด้านใน d (วนทวนเข็ม)"""
    o = np.asarray(o, float)
    e1, e2 = A_unit(o - np.roll(o, 1, 0)), A_unit(np.roll(o, -1, 0) - o)
    n = A_unit(np.stack([-e1[:, 1] - e2[:, 1], e1[:, 0] + e2[:, 0]], 1))
    k = np.maximum(np.abs(n[:, 0] * -e1[:, 1] + n[:, 1] * e1[:, 0]), 0.5)
    return [tuple(p) for p in o + n * (d / k)[:, None]]


def A_unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def shards(polys, gap, hf, thick, slot, step=0.02, edge=None):
    """แผ่นกระเบื้องแตก: polys = รายการเส้นรอบรูป (x, z) เมตร  หดออกจากกัน gap  โค้งตามผิว y = hf(x, z)"""
    out = []
    for o in polys:
        ar = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, list(o[1:]) + [o[0]]))
        o = inset(o if ar > 0 else list(reversed(o)), gap / 2)
        V, T, _ = fill2d(o, step)
        out.append(rimmed(V, T, lambda x, z: (x, hf(x, z), z), lambda x, z: (x * 0.97, hf(x, z) + thick, z), slot, edge, 46, closed=False))
    return out


def extrude(section, pts, slot, up=(0, 0, 1), scale=None, fslots=None, angle=32, caps=True):
    """รีดหน้าตัดตามเส้นทาง (ราง คาน)  section = [(ขวาง, สูง)] วนทวนเข็มเมื่อมองสวนทิศเดิน   scale(t) -> (ขวาง, สูง)  fslots = ช่องสีต่อด้าน"""
    P = np.asarray(pts, float)
    T = A_unit(np.gradient(P, axis=0))
    n, m = len(P), len(section)
    V = []
    for i in range(n):
        x = A_unit(np.cross(T[i], np.asarray(up, float)))
        z = np.cross(x, T[i])
        sx, sz = scale(i / (n - 1)) if scale else (1, 1)
        V += [P[i] + x * a * sx + z * b * sz for a, b in section]
    F, fs = [], []
    for i in range(n - 1):
        for j in range(m):
            k = (j + 1) % m
            F.append((i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j))
            fs.append(fslots[j] if fslots else slot)
    if caps:
        F += [tuple(range(m - 1, -1, -1)), tuple((n - 1) * m + j for j in range(m))]
        fs += [slot, slot]
    ch = S.Chunk(V, F, slot, None, angle, fslot=fs)
    vol = 0.0
    c = ch.v.mean(0)
    for f in F:
        a = ch.v[f[0]] - c
        for i in range(1, len(f) - 1):
            vol += float(np.dot(a, np.cross(ch.v[f[i]] - c, ch.v[f[i + 1]] - c)))
    if vol < 0:
        ch.f = [tuple(reversed(f)) for f in ch.f]
    return ch


def rail_section(h=0.16, foot=0.075, head=0.036, web=0.009):
    """หน้าตัดรางรถไฟ: ฐานกว้าง เอวบาง หัวมน  จุดกำเนิดอยู่ใต้ฐาน"""
    return [(-foot, 0), (foot, 0), (foot, h * 0.07), (web * 1.6, h * 0.20), (web, h * 0.30), (web, h * 0.68), (head, h * 0.77), (head, h * 0.95), (head * 0.6, h),
            (-head * 0.6, h), (-head, h * 0.95), (-head, h * 0.77), (-web, h * 0.68), (-web, h * 0.30), (-web * 1.6, h * 0.20), (-foot, h * 0.07)]


def grab(sc, T, sx, bone, k=1.0, r=0.0095, gap=0.021, bar=0.013, wrist=0.058, thumb=True, blend=0.006):
    """มือผอมกำด้าม (ปั้นในกรอบอาวุธ: ด้ามตามแกน Z ข้อมืออยู่ +Y)  T = พาจุดไปพิกัดโลก  sx = +1 มือขวา -1 มือซ้าย"""
    w = (0, wrist, 0)
    q = bar + r
    for i in range(4):
        z = (1.5 - i) * gap
        kn = (-sx * q * 0.95, 0.014 * k, z * 0.95)
        sc.add(S.cone(T(w), T(kn), r * 1.25, r * 1.2), blend, bone)
        sc.tube([T(kn), T((-sx * q * 0.85, -q * 0.75, z)), T((sx * q * 0.15, -q * 1.12, z)), T((sx * q * 0.98, -q * 0.30, z)), T((sx * q * 0.70, q * 0.65, z))],
                [r * 1.2, r * 1.12, r, r * 0.95, r * 0.75], bone, k=blend * 0.5, n=6)
    if thumb:
        z = 2.35 * gap
        sc.tube([T((sx * 0.004, wrist * 0.86, z * 0.35)), T((sx * q * 0.95, q * 0.75, z * 0.85)), T((sx * q * 0.75, -q * 0.75, z)), T((-sx * q * 0.2, -q * 1.1, z))], [r * 1.25, r * 1.2, r, r * 0.75], bone, k=blend, n=6)
    return sc


def sleeve(rings, slot, seg, dark, depth=0.06, angle=55):
    """แขนเสื้อ/ขากางเกงปลายเปิด: ผิวนอกอย่างเดียว ปลายม้วนกลับเข้าไปเป็นโพรงมืด (เบากว่า loft หนา)"""
    e = rings[-1]
    d = S.norm(e["dir"])
    r = e["r"] if hasattr(e["r"], "__len__") else (e["r"], e["r"])
    inn = {**e, "c": S.v3(e["c"]) - d * depth, "r": (r[0] * 0.72, r[1] * 0.72)}
    ch = S.loft(list(rings) + [inn], slot, seg, angle=angle, cap=(True, True))
    n = len(rings)
    ch.fslot = [slot] * ((n - 1) * seg) + [dark] * seg + [slot, dark]
    return ch


def ring_weights(cols, levels, parent, center=(0.0, 0.0)):
    """น้ำหนักผ้ารอบตัว: cols = [(มุมองศา, [กระดูกบนลงล่าง])] เรียงมุมจากน้อยไปมาก  levels = [z ข้อต่อบน..ปลาย]
    คืนฟังก์ชัน (จุด) -> dict"""
    an = [c[0] for c in cols]

    def fn(p, th=None):
        th = (math.degrees(math.atan2(p[1] - center[1], p[0] - center[0])) if th is None else th) % 360
        i = max([k for k, a in enumerate(an) if a <= th], default=-1)
        a, b = cols[i], cols[(i + 1) % len(cols)]
        a0, a1 = a[0] - (360 if i < 0 else 0), b[0] + (360 if i == len(cols) - 1 else 0)
        t = (th - a0) / max(a1 - a0, 1e-6)
        t = t * t * (3 - 2 * t)
        return blend_down(p[2], levels, parent, [(1 - t, a[1]), (t, b[1])])

    return fn


def blend_down(z, levels, parent, chains):
    n = len(levels) - 1
    if z >= levels[0]:
        x = (levels[0] - z) / max(levels[0] - levels[1], 1e-6)
    else:
        x = float(n)
        for i in range(n):
            if z >= levels[i + 1]:
                x = i + (levels[i] - z) / (levels[i] - levels[i + 1])
                break
    o = {parent: min(max(0.5 - x, 0), 1)}
    for w, bs in chains:
        for i, b in enumerate(bs):
            a = 1 - abs(x - (i + 0.5))
            if i == n - 1 and x > n - 0.5:
                a = 1
            if a > 0 and w > 1e-3:
                o[b] = o.get(b, 0) + a * w
    return {b: a for b, a in o.items() if a > 1e-3}


def skin(ch, fn):
    """ใส่น้ำหนักกระดูกต่อจุดจากฟังก์ชัน (จุด)->dict"""
    w = {}
    for i, p in enumerate(ch.v):
        for b, a in fn(p).items():
            w.setdefault(b, np.zeros(len(ch.v), S.F))[i] = a
    ch.w = w
    return ch


def tint(ch, fn):
    """ไล่ความเข้มต่อจุด (คราบ เงา ชายผ้าหม่น)"""
    ch.c = ch.c * np.array([[min(1.0, max(0.0, fn(p)))] for p in ch.v], S.F)
    return ch


def breakdown(m):
    """พิมพ์จำนวนสามเหลี่ยมต่อชิ้น (ตั้ง TRIS=1 ตอนรัน)"""
    print(" ".join(f"{i}:{M._tri_count(c.f)}s{c.slot}" for i, c in enumerate(m.chunks)))


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


# ================================================================ ผู้โดยสารตกค้าง
NAME = "commuter"
PAL = {0: "#40444f", 1: "#6b4c2c", 2: "#2d2f3c", 3: "#8a8271", 4: "#c4beb3", 5: "#a87428", 6: "#7c7d88", 7: "#17161d", 8: "#4a352a", 9: "#a8a496", 10: "#2b2d38", 11: "#4a4d5e",
       12: "#99947f", 20: "#8d93a3", 21: "#2b2c38", 22: "#74502c", 24: "#ffc14a"}

BONES = HU.human_bones(1.80, shoulder=0.165, hip=0.070, arm=1.22, leg=1.12, neck=1.25, extra=False)
RG, GR = HU.grip_frame(BONES, ".R")
LG, GL = HU.grip_frame(BONES, ".L")
at_r = lambda p: tuple(RG @ np.asarray(p, float) + GR)
at_l = lambda p: tuple(LG @ np.asarray(p, float) + GL)
CROWN, RIB, NRIB = 0.92, 0.70, 8                       # ร่ม: จุดยอดผ้า ความยาวซี่ จำนวนซี่
TIP = 1.16
RIBA = [i * TAU / NRIB + 0.3 for i in range(NRIB)]
BONES["umb"] = ("grip.R", at_r((0, 0, 0.12)), at_r((0, 0, CROWN)))
for _i, _a in enumerate(RIBA):
    BONES[f"rib{_i}"] = ("umb", at_r((0, 0, CROWN)), at_r((0.03 * math.cos(_a), 0.03 * math.sin(_a), CROWN - RIB)))
COLS = [("fl", 305), ("bl", 62), ("br", 118), ("fr", 235)]
CZ = [1.02, 0.68, 0.32]
for _n, _a in COLS:
    _c, _s = math.cos(math.radians(_a)), math.sin(math.radians(_a))
    BONES[_n + "1"] = ("hips", (0.13 * _c, 0.10 * _s, CZ[0]), (0.19 * _c, 0.155 * _s, CZ[1]))
    BONES[_n + "2"] = (_n + "1", (0.19 * _c, 0.155 * _s, CZ[1]), (0.25 * _c, 0.21 * _s, CZ[2]))
BONES["tie1"] = ("chest", (0, -0.105, 1.50), (0, -0.135, 1.32))
BONES["tie2"] = ("tie1", (0, -0.135, 1.32), (0, -0.140, 1.12))
BONES["strap1"] = ("grip.L", at_l((0, -0.105, 0)), at_l((0, -0.27, 0)))
BONES["strap2"] = ("strap1", at_l((0, -0.27, 0)), at_l((0, -0.45, 0)))
BONES["bag"] = ("hips", (0.155, 0.02, 1.12), (0.185, 0.03, 0.76))


def coat_at(th, z, fold=1.0):
    """ผิวเสื้อโค้ตที่มุม th (องศา) ความสูง z"""
    T = [(1.625, 0.062, 0.066, 0.010, 2.0), (1.585, 0.135, 0.080, 0.012, 1.7), (1.545, 0.268, 0.078, 0.010, 1.35), (1.49, 0.232, 0.104, 0.008, 1.7), (1.38, 0.176, 0.122, 0.006, 2.0),
         (1.22, 0.138, 0.108, 0.004, 2.0), (1.12, 0.126, 0.100, 0.004, 2.0), (1.02, 0.150, 0.120, 0.006, 2.0), (0.80, 0.196, 0.165, 0.014, 2.0), (0.55, 0.238, 0.205, 0.024, 2.0), (0.20, 0.290, 0.262, 0.036, 2.0)]
    zs = [r[0] for r in T][::-1]
    rx, ry, cy, pw = [float(np.interp(z, zs, [r[k] for r in T][::-1])) for k in (1, 2, 3, 4)]
    a = math.radians(th)
    c, s = math.cos(a), math.sin(a)
    q = (abs(c) ** pw + abs(s) ** pw) ** (-1 / pw)
    f = 1 + fold * 0.085 * smooth(1.10, 0.35, z) * math.sin(a * 9 + 0.6) + fold * 0.02 * smooth(1.05, 1.35, z) * math.sin(a * 5 + z * 9)
    return rx * c * q * f, ry * s * q * f + cy, z


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    h = {n: np.array(b[1]) for n, b in BONES.items()}
    m = M.Model(NAME, PAL, ao=0.62)
    R = S.rot_xyz

    # ---- ความว่างเปล่าในสูท: ลำตัวผอมดำ + กางเกง
    b = S.Sculpt(7, voxel=0.016, adapt=0.4, wsoft=0.03)
    b.add(S.ell((0, 0.012, 1.44), (0.112, 0.078, 0.13)), 0.05, "chest")
    b.add(S.ell((0, 0.008, 1.24), (0.070, 0.058, 0.13)), 0.06, "spine")
    b.add(S.ell((0, 0.006, 1.09), (0.098, 0.074, 0.075)), 0.05, "hips")
    b.add(S.cone((0, 0.012, 1.52), (0, 0.004, 1.70), 0.036, 0.034), 0.03, "neck")
    m.sculpt(b, tris=80)
    t = S.Sculpt(2, voxel=0.0135, adapt=0.35, wsoft=0.025)
    hp, kn, an = h["thigh.L"], h["shin.L"], h["foot.L"]
    t.add(S.ell((0, 0.006, 1.06), (0.108, 0.082, 0.075)), 0.04, "hips")
    t.add(S.cone(hp + (0.008, 0, -0.02), kn, 0.066, 0.043), 0.04, "thigh.L", mir=True)
    t.add(S.ell(kn + (0, -0.010, 0.0), (0.045, 0.046, 0.055)), 0.02, "shin.L", mir=True)
    t.add(S.cone(kn, kn * 0.50 + an * 0.50, 0.043, 0.040), 0.02, "shin.L", mir=True)
    t.add(S.cone(kn * 0.50 + an * 0.50, an + (0, 0, 0.045), 0.040, 0.047), 0.02, "shin.L")          # ขากางเกงซ้ายยาวถึงรองเท้า ขวาขาดครึ่งแข้ง
    m.sculpt(t, tris=260)
    # ---- กระดูก: ซี่โครง ปลายแขนซ้าย แข้งขวา มือ เท้าเปล่า
    o = S.Sculpt(3, voxel=0.0078, adapt=0.35, wsoft=0.012)
    for i in range(4):
        z = 1.475 - 0.048 * i
        o.tube([(0.012, -0.072, z - 0.022), (0.055, -0.078, z - 0.010), (0.100, -0.040, z + 0.012), (0.112, 0.012, z + 0.028)], [0.0080, 0.0095, 0.0085, 0.007], "chest", k=0.006, n=5, mir=True)
    o.add(S.cone((0, -0.070, 1.485), (0, -0.074, 1.30), 0.012, 0.009), 0.01, "chest")
    m.sculpt(o, tris=100, field=False)
    o = S.Sculpt(3, voxel=0.0075, adapt=0.3, wsoft=0.012)
    e, w = h["forearm.L"], h["hand.L"]
    for d in (0.015, -0.015):
        o.tube([e + (0, d * 0.7, 0), (e + w) / 2 + (d * 0.3, d * 1.35, 0), w + (0, d * 0.6, 0)], [0.0145, 0.0105, 0.0125], "forearm.L", k=0.008, n=6)
    grab(o, at_l, -1, "hand.L", r=0.0100, bar=0.012, wrist=0.056)
    grab(o, at_r, 1, "hand.R", r=0.0100, bar=0.013, wrist=0.056)
    m.sculpt(o, tris=310, field=False)
    o = S.Sculpt(3, voxel=0.0080, adapt=0.3, wsoft=0.012)
    mx = lambda p: np.asarray(p, float) * (-1, 1, 1)
    s0, s1 = mx(kn * 0.55 + an * 0.45), mx(an)
    o.tube([s0 + (0, 0, 0.05), (s0 + s1) / 2, s1], [0.018, 0.013, 0.017], "shin.R", k=0.008, n=5)
    o.add(S.ell(s1 + (0, 0.026, -0.052), (0.019, 0.030, 0.030)), 0.016, "foot.R")
    for i, dx in enumerate((0.024, 0.009, -0.006, -0.021)):
        o.tube([s1 + (0, -0.005, -0.020), (s1[0] + dx * 0.8, -0.055, 0.036), (s1[0] + dx * 1.25, -0.118 + 0.012 * i, 0.012), (s1[0] + dx * 1.4, -0.158 + 0.016 * i, 0.009)], [0.014, 0.0105, 0.0095, 0.006], "foot.R", k=0.007, n=6)
    m.sculpt(o, tris=116, field=False)
    # รองเท้าหนังข้างซ้าย
    f = S.Sculpt(21, voxel=0.0115, adapt=0.4)
    f.add(S.ell(an + (0, 0.012, -0.030), (0.036, 0.050, 0.046)), 0.02, "foot.L")
    f.add(S.ell(an + (0.003, -0.085, -0.052), (0.040, 0.102, 0.034)), 0.03, "foot.L")
    f.cut(S.halfspace((0, 0, 0), (0, 0, 1), 3), 0.003)
    m.sculpt(f, tris=80, field=False)

    # ---- เสื้อโค้ต: ตัวเสื้อ + ชายแปดริ้ว
    col = [(62, ["bl1", "bl2"]), (118, ["br1", "br2"]), (235, ["fr1", "fr2"]), (305, ["fl1", "fl2"])]
    below = ring_weights(col, CZ, "hips")

    def cw(p):
        if p[2] < 1.06:
            return below(p)
        if p[2] > 1.40:
            return {"chest": 1.0}
        a, b_ = smooth(1.06, 1.18, p[2]), smooth(1.24, 1.40, p[2])
        return {"hips": 1 - a, "spine": a * (1 - b_), "chest": b_}

    zt = [1.625, 1.585, 1.545, 1.48, 1.30, 1.12, 1.00]
    gp = [34, 40, 40, 36, 22, 7, 12]
    body = cloth(lambda u, v: coat_at(-90 + float(np.interp(v * 6, range(7), gp)) + u * (360 - 2 * float(np.interp(v * 6, range(7), gp))), float(np.interp(v * 6, range(7), zt))), 10, 6, 0.010, 0, 1, flip=True)
    m.add(skin(body, cw))
    # แผ่นหลังขาดเฉียง เห็นซี่โครงข้างใน (จุดพักสายตาจากมุมกล้องหลัง)
    tear = [(-0.105, 1.475), (-0.050, 1.455), (0.010, 1.475), (0.070, 1.440), (0.112, 1.375), (0.070, 1.345), (0.040, 1.290), (0.000, 1.330), (-0.030, 1.300), (-0.062, 1.375)]
    by = lambda x, z, d: coat_at(90 - math.degrees(math.asin(max(-1, min(1, x / float(np.interp(z, (1.22, 1.38, 1.49), (0.138, 0.176, 0.232))))))), z)[1] + d
    V, T, _ = fill2d([(-x, z) for x, z in tear], 0.07)
    hole = S.Chunk([(-x, by(-x, z, 0.004), z) for x, z in V], T, 7, None, 60)
    m.add(skin(hole, cw))
    for (x0, z0), (x1, z1) in (((-0.066, 1.452), (0.098, 1.402)), ((-0.056, 1.408), (0.088, 1.358)), ((-0.050, 1.362), (0.050, 1.318))):
        m.add(ribbon([(x0, by(x0, z0, 0.005), z0), ((x0 + x1) / 2, by((x0 + x1) / 2, (z0 + z1) / 2 + 0.010, 0.012), (z0 + z1) / 2 + 0.010), (x1, by(x1, z1, 0.005), z1)], 0.021, 0.014, 3, (0, 0, 1), 4), bone="chest")
    for (x0, z0), (x1, z1), (x2, z2) in (((-0.112, 1.482), (-0.058, 1.458), (-0.074, 1.412)), ((0.066, 1.446), (0.116, 1.378), (0.098, 1.352)), ((-0.034, 1.302), (0.002, 1.332), (0.030, 1.262))):
        m.add(ribbon([(x0, by(x0, z0, 0.004), z0), (x1, by(x1, z1, 0.030), z1), (x2, by(x2, z2, 0.052), z2)], 0.046, 0.010, 0, (0.5, 0.2, 0.8), 3, (1, 0.8, 0)), bone="chest")
    hem = [0.40, 0.17, 0.56, 0.24, 0.44, 0.13, 0.52, 0.30]
    n = len(hem)
    for i in range(n):
        g0, g1 = -90 + 12 + i * 336 / n - 3, -90 + 12 + (i + 1) * 336 / n + 3

        def P(u, v, g0=g0, g1=g1, i=i):
            z0 = 1.035
            tw = (0.5 - abs(u - 0.5)) * 2
            low = hem[i] + (0.13 * (1 - tw) if i % 2 else 0.10 * u) + 0.05 * math.sin(i * 2.1 + u * 7)
            z = z0 + (low - z0) * v
            th = g0 + (g1 - g0) * (0.5 + (u - 0.5) * (1 - 0.30 * v ** 3))
            x, y, _ = coat_at(th, z)
            k = 1.02 + 0.015 * (i % 2)
            return x * k, y * k, z

        c = cloth(P, 3, 3, 0.010, 0, 1, flip=True)
        m.add(tint(skin(c, cw), lambda p: 0.62 + 0.38 * smooth(0.22, 0.75, p[2])))
    # ปกตั้ง + ปกแบะ
    clr = lambda u, v: (lambda a, r: (r * 1.02 * math.cos(a), r * math.sin(a) + 0.012 + 0.030 * (1 - v), 1.585 + (1 - v) * (0.115 - 0.045 * abs(2 * u - 1) ** 2)))(math.radians(-42 + u * 264), 0.088 + 0.034 * (1 - v))
    c = cloth(clr, 8, 2, 0.012, 0, 1, flip=True)
    m.add(c, bone="chest")
    for sx in (-1, 1):
        o_ = [(0.050, 1.592), (0.128, 1.560), (0.150, 1.475), (0.112, 1.462), (0.128, 1.430), (0.018, 1.135), (0.020, 1.30)]
        V, T, _ = fill2d(list(reversed(o_)), 0.09)
        ly = lambda x, z: coat_at(-90 + math.degrees(math.asin(min(1, x / 0.24))), z, 0)[1] - 0.012
        lp = rimmed(V, T, lambda x, z: (x * sx, ly(x, z) - 0.010, z), lambda x, z: (x * sx, ly(x, z) + 0.004, z), 0, None, 25, closed=False)
        if sx < 0:
            lp.f = [tuple(reversed(q)) for q in lp.f]
        m.add(tint(skin(lp, cw), lambda p: 1.0))
    for z in (1.175, 1.105):                                  # กระดุมเหลืออยู่สองเม็ด
        x, y, _ = coat_at(-90, z, 0)
        m.add(S.lathe([(0.014, 0), (0.012, 0.009)], 22, 6, (0.020, y - 0.008, z), axis=(0, -1, 0)), bone="spine")
    # แขนเสื้อ: ขวายาวถึงข้อมือ ซ้ายรูดลงมากองที่ศอก
    for sd, sx, ends in ((".R", -1, 1.0), (".L", 1, 0.12)):
        u, fo, ha = h["upperarm" + sd], h["forearm" + sd], h["hand" + sd]
        d1, d2 = S.norm(S.v3(fo) - S.v3(u)), S.norm(S.v3(ha) - S.v3(fo))
        rg = [dict(c=u + d1 * 0.02, r=(0.062, 0.058), dir=d1, bone={"chest": 0.35, "upperarm" + sd: 0.65}), dict(c=u + d1 * 0.13, r=0.056, dir=d1, bone="upperarm" + sd)]
        if sx < 0:
            rg += [dict(c=fo, r=0.050, dir=d1 + d2, bone={"upperarm" + sd: 0.5, "forearm" + sd: 0.5}), dict(c=fo + (ha - fo) * 0.55, r=0.048, dir=d2, bone="forearm" + sd),
                   dict(c=fo + (ha - fo) * 0.93, r=0.056, dir=d2, bone="forearm" + sd, zwob=lambda q: 0.014 * math.sin(3 * q))]
        else:
            rg += [dict(c=u + d1 * 0.22, r=0.066, dir=d1, bone="upperarm" + sd), dict(c=u + d1 * 0.26, r=0.055, dir=d1, bone="upperarm" + sd),
                   dict(c=fo + d2 * 0.015, r=0.070, dir=d1 + d2, bone={"upperarm" + sd: 0.6, "forearm" + sd: 0.4}, zwob=lambda q: 0.020 * math.sin(3 * q + 1) + 0.010 * math.sin(7 * q))]
        m.add(sleeve(rg, 0, 8, 7))
    # ไม้แขวน: ลวดโผล่บ่าสองข้างกับตะขอหลังท้ายทอย (จุดเด่นจากด้านหลัง-บน)
    m.add(S.pipe([(0, 0.050, 1.60), (0, 0.095, 1.70), (0, 0.100, 1.86), (0.012, 0.100, 1.945), (0.075, 0.100, 1.985), (0.125, 0.100, 1.930), (0.105, 0.100, 1.865)], (0.0115, 0.0100), 20, 5, 12), bone="chest")
    for sx in (-1, 1):
        m.add(S.pipe([(0.225 * sx, 0.012, 1.560), (0.285 * sx, 0.010, 1.536), (0.300 * sx, 0.010, 1.512), (0.280 * sx, 0.010, 1.497), (0.215 * sx, 0.010, 1.497)], 0.0100, 20, 4, 6), bone="chest")
    # คอเสื้อเชิ้ต เนกไท
    for sx in (-1, 1):
        m.add(S.slab([(0.0, 0.0), (0.046, 0.030), (0.052, -0.004), (0.026, -0.050)] if sx > 0 else [(0.0, 0.0), (-0.046, 0.030), (-0.052, -0.004), (-0.026, -0.050)], 0.010, 6, "xz", 0.003).xform(R((-24, 0, 12 * sx)), (0.004 * sx, -0.074, 1.565)), bone="chest")
    m.add(S.bbox((0, -0.092, 1.545), (0.021, 0.014, 0.022), 5, 0, (-14, 0, 5), taper=0.75), bone="chest")
    m.add(ribbon([(0, -0.098, 1.53), (0.004, -0.122, 1.42), (0.0, -0.138, 1.30), (0.006, -0.142, 1.17), (0.003, -0.142, 1.135), (0.0, -0.142, 1.07)], 0.064, 0.014, 5, (1, 0, 0), None, (0.42, 0.62, 0.82, 1.0, 1.0, 0.0), ["tie1", "tie2"]))
    # กระเป๋าเอกสารสะพายเฉียง มีตั๋วเปล่าโผล่
    for pts in ([(-0.10, -0.085, 1.555), (0.02, -0.128, 1.40), (0.115, -0.105, 1.22), (0.158, -0.030, 1.10)], [(-0.10, 0.075, 1.560), (0.02, 0.138, 1.40), (0.110, 0.120, 1.22), (0.158, 0.060, 1.10)]):
        m.add(skin(ribbon(pts, 0.032, 0.012, 8, (0.45, 0, -0.9), 5), cw))
    bg = S.bbox((0.196, 0.020, 0.945), (0.036, 0.142, 0.098), 8, 0.014, (0, -6, 0))
    fl = S.slab([(-0.146, 0.004), (0.146, 0.004), (0.146, -0.070), (0.060, -0.100), (-0.060, -0.100), (-0.146, -0.070)], 0.014, 8, "yz", 0.004).xform(R((0, -6, 0)), (0.236, 0.020, 1.046))
    m.add(bg, bone="bag")
    m.add(tint(fl, lambda p: 1.0), bone="bag")
    m.add(S.bbox((0.246, 0.020, 0.958), (0.006, 0.020, 0.016), 20, 0, (0, -6, 0)), bone="bag")
    for i, (y, a, l) in enumerate(((-0.075, 14, 0.060), (-0.030, -8, 0.085), (0.030, 20, 0.055), (0.078, -16, 0.072))):
        m.add(S.bbox((0.192 + 0.008 * (i % 2), y, 1.050 + l * 0.3), (0.003, 0.028, l * 0.62), 12, 0, (a, -8, 0)), bone="bag")

    # ---- หัว: กะโหลกดำ ผมปาดเรียบ หน้ากากกระเบื้องร้าว
    hz = 1.785
    k = S.Sculpt(21, voxel=0.0115, adapt=0.35)
    k.add(S.ell((0, 0.022, hz + 0.008), (0.079, 0.092, 0.104)), 0.02, "head")
    k.add(S.ell((-0.020, -0.012, hz + 0.090), (0.062, 0.074, 0.034), (12, 8, 0)), 0.03, "head")
    k.cut(S.ell((0.034, -0.02, hz + 0.128), (0.006, 0.10, 0.016), (6, 0, 0)), 0.008)
    m.sculpt(k, tris=140, field=False)
    for x0, x1, zz, ww in ((-0.046, -0.060, 0.035, 0.024), (-0.022, -0.030, 0.058, 0.020), (0.046, 0.062, 0.050, 0.020)):       # ปอยผมตกหน้าผาก
        m.add(ribbon([(x0 * 0.5, -0.060, hz + 0.116), (x0, -0.094, hz + 0.098), (x1, -0.106, hz + zz)], ww, 0.010, 21, (1, 0, 0), 4, (0.5, 1, 0.7, 0)), bone="head")
    rx, ry, rz = 0.094, 0.096, 0.136
    mz = hz - 0.006

    def hf(x, z):
        e_ = max(0.0, 1 - (x / rx) ** 2 - ((z - mz) / rz) ** 2)
        nz = (z - mz) / 0.118
        nose = 0.017 * math.exp(-(x / 0.0135) ** 2) * smooth(0.22, -0.16, nz) * smooth(-0.34, -0.20, nz)
        chk = 0.005 * math.exp(-((abs(x) - 0.040) / 0.022) ** 2 - ((nz + 0.16) / 0.22) ** 2)
        brow = 0.005 * math.exp(-((nz - 0.34) / 0.14) ** 2)
        eye = -0.006 * math.exp(-((abs(x) - 0.034) / 0.020) ** 2 - ((nz - 0.10) / 0.12) ** 2)
        return -0.018 - ry * math.sqrt(e_) - nose - chk - brow - eye

    def rim(a):
        a = math.radians(a)
        s_ = math.sin(a)
        return math.cos(a) * (1 - 0.24 * max(0, -s_) ** 2), s_

    arc = lambda a, b, n_: [rim(a + (b - a) * i / n_) for i in range(n_ + 1)]
    Lo, Li, Lu, Ll = (0.74, 0.05), (0.20, 0.13), (0.50, 0.235), (0.48, 0.03)
    Ri, Ro, Ru, Rl = (-0.20, 0.12), (-0.74, 0.03), (-0.46, 0.175), (-0.46, 0.045)
    c1, c2, c3, nb = (0.00, 0.70), (0.17, 0.46), (0.54, 0.58), (0.03, 0.175)
    d1, d2, d3, d4, e1 = (0.30, -0.20), (0.13, -0.40), (0.24, -0.70), (0.58, -0.30), (0.33, 0.045)
    polys = [arc(97, 172, 7) + [Ro, Ru, Ri, nb, Li, (0.33, 0.215), c2, c1],
             arc(52, 97, 4) + [c1, c2, (0.33, 0.215), Lu, c3],
             arc(8, 52, 4) + [c3, Lu, (0.64, 0.17), Lo],
             arc(172, 288, 10) + [d3, d2, d1, e1, Li, nb, Ri, Rl, Ro],
             arc(-30, 8, 4) + [Lo, Ll, e1, d1, d4]]
    sc = lambda q: [(x * 0.081, mz + z * 0.118) for x, z in q]
    for q in shards([sc(p) for p in polys], 0.0052, hf, 0.010, 4, 0.024, 9):
        m.add(q, bone="head")
    g = S.Sculpt(24, voxel=0.013, adapt=0.5)
    g.add(S.ell((0, -0.012, mz), (0.076, 0.080, 0.112)), 0.01, "head")
    g.cut(S.halfspace((0, -0.030, 0), (0, -1, 0)), 0.002)
    m.sculpt(g, tris=80, field=False)
    for i, (x, z) in enumerate(((-0.30, -0.47), (-0.17, -0.515), (-0.02, -0.525))):                       # ปากยิ้มสุภาพ (เส้นเดียว)
        nx = [(-0.17, -0.515), (-0.02, -0.525), (0.08, -0.505)][i]
        a_, b_ = sc([(x, z)])[0], sc([nx])[0]
        pa, pb = (a_[0], hf(*a_) - 0.0015, a_[1]), (b_[0], hf(*b_) - 0.0015, b_[1])
        m.add(S.quad((pa[0], pa[1], pa[2] - 0.0026), (pb[0], pb[1], pb[2] - 0.0026), (pb[0], pb[1], pb[2] + 0.0026), (pa[0], pa[1], pa[2] + 0.0026), 7), bone="head")

    # ---- ห่วงโหนรถไฟในมือซ้าย: สายขาดชี้ฟ้าเองราวกับยังแขวนอยู่
    m.add(S.pipe([at_l(p) for p in ((0, 0, -0.062), (0, 0, 0.062), (0, -0.030, 0.076), (0, -0.095, 0.030), (0, -0.108, 0.0), (0, -0.095, -0.030), (0, -0.030, -0.076), (0, 0, -0.062))], 0.0115, 9, 5, 11, cap=False), bone="grip.L")
    m.add(ribbon([at_l(p) for p in ((0, -0.095, 0), (0, -0.20, 0.004), (0, -0.30, -0.004), (0, -0.40, 0.006), (0, -0.47, -0.012))], 0.050, 0.010, 8, LG @ np.array([0, 0, 1.0]), None, (0.9, 1, 1, 0.95, 0.2), ["strap1", "strap2"]))
    m.add(S.bbox((0, 0, 0), (0.012, 0.014, 0.030), 20, 0).xform(LG, at_l((0, -0.118, 0))), bone="grip.L")

    # ---- ร่ม: ด้ามงอ ก้าน ผ้าแปดซี่ (หุบในท่าพัก กางด้วยช่อง open) ปลายซี่เป็นหนาม
    hold = lambda c_: c_.xform(RG, GR)
    m.add(hold(S.pipe([(0, 0, 0.09), (0, 0, -0.05), (0, 0.004, -0.115), (0, 0.040, -0.160), (0, 0.085, -0.140), (0, 0.094, -0.095)], (0.0125, 0.0140, 0.0140, 0.0115), 22, 6, 8)), bone="grip.R")
    m.add(hold(S.pipe([(0, 0, 0.08), (0, 0, CROWN)], 0.0085, 20, 4, cap=False)), bone="umb")
    m.add(hold(S.lathe([(0.022, CROWN - 0.012), (0.026, CROWN + 0.004), (0.013, CROWN + 0.040), (0.009, CROWN + 0.09), (0.0, TIP)], 20, 6)), bone="umb")
    sr, rr = [0.0, 0.16, 0.40, RIB], [0.014, 0.040, 0.056, 0.047]
    sm, rm = [0.0, 0.15, 0.37, RIB * 0.885], [0.010, 0.026, 0.034, 0.030]
    gone = {(5, 2), (11, 1), (12, 2)}
    for lay, slot, off in ((0, 10, 0.0), (1, 11, 0.006)):
        V, F, Wt = [], [], {}
        for j in range(4):
            for i in range(NRIB * 2):
                rb = i % 2 == 0
                a = RIBA[i // 2] + (0 if rb else TAU / NRIB / 2)
                s_, r_ = (sr[j], rr[j]) if rb else (sm[j], rm[j])
                r_ = max(r_ - off, 0.004)
                V.append((r_ * math.cos(a), r_ * math.sin(a), CROWN - s_))
                for bn, ww in ([(f"rib{i // 2}", 1.0)] if rb else [(f"rib{i // 2}", 0.5), (f"rib{(i // 2 + 1) % NRIB}", 0.5)]):
                    Wt.setdefault(bn, np.zeros(NRIB * 8, S.F))[len(V) - 1] = ww
        for j in range(3):
            for i in range(NRIB * 2):
                if (i, j) in gone:
                    continue
                q = (i + 1) % (NRIB * 2)
                fc = (j * 16 + i, (j + 1) * 16 + i, (j + 1) * 16 + q, j * 16 + q)
                F.append(fc if lay == 0 else tuple(reversed(fc)))
        m.add(hold(S.Chunk(V, F, slot, None, 35, weights=Wt)))
    for i, a in enumerate(RIBA):
        c_, s_ = math.cos(a), math.sin(a)
        m.add(hold(S.lathe([(0.0095, 0), (0.0, 0.130)], 20, 4, (0.047 * c_, 0.047 * s_, CROWN - RIB + 0.012), axis=(-0.012 * c_, -0.012 * s_, -1))), bone=f"rib{i}")
    ob = m.build(rig)
    if os.environ.get("TRIS"):
        breakdown(m)
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, META)
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


STRIDE, DUTY, STEP = 1.02, 0.56, 0.84
META = dict(height=1.9, radius=0.36, eye=1.78, walkSpeed=round(STRIDE / (DUTY * STEP), 2), attacks=dict(
    attack1=dict(dur=1.05, hit=[0.50], shape="line", range=2.6, width=0.8, lunge=0.9), attack2=dict(dur=1.5, hit=[0.64, 0.84], shape="circle", range=2.3)))


def animate(rig):
    caps = [("thigh.L", BONES["thigh.L"][1], "thigh.L", BONES["thigh.L"][2], 0.088), ("thigh.R", BONES["thigh.R"][1], "thigh.R", BONES["thigh.R"][2], 0.088),
            ("shin.L", BONES["shin.L"][1], "shin.L", BONES["shin.L"][2], 0.075), ("shin.R", BONES["shin.R"][1], "shin.R", BONES["shin.R"][2], 0.075), ("hips", (0, 0, 1.12), "hips", (0, 0, 0.98), 0.125)]
    skirt = Sway([[c + "1", c + "2"] for c in ("bl", "br", "fr", "fl")], freq=(5.0, 3.2), drag=2.6, caps=caps, link=True, ring=False)
    tie = Sway([["tie1", "tie2"]], freq=(3.0, 1.5), drag=1.6, caps=[("chest", (0, 0.01, 1.52), "spine", (0, 0.0, 1.10), 0.118)])
    strap = Sway([["strap1", "strap2"]], freq=(2.2, 1.0), drag=2.6, grav=-7.0, floor=0.02)
    bag = Sway([["bag"]], freq=4.0, drag=1.2, caps=[("thigh.L", BONES["thigh.L"][1], "thigh.L", BONES["thigh.L"][2], 0.13)])
    H = Walker(rig)
    u0 = A._n(RG @ np.array([0, 0, 1.0]))
    H.setup([skirt, tie, strap, bag], dict(
        open=[(f"rib{i}", RG @ np.cross((0, 0, -1.0), (math.cos(a), math.sin(a), 0)), 84.0) for i, a in enumerate(RIBA)], spin=[("umb", u0, 360.0)]))
    K, mg = A.K, A.merge
    hang = dict(lh=(-0.205, 0.085, 0.475), lw=(0.25, 1, 0.0), le=(-1, 0.10, -0.2))
    # ยืนโหนเหมือนอยู่ในรถไฟที่กำลังวิ่ง ร่มเป็นไม้เท้า
    B = mg(A.DEFAULT, hang, hip=(0.035, 0.02, -0.035), hrot=(6, 5, 4), chest=(-6, 15, -7), head=(-6, 10, 13), rh=(0.215, 0.215, -0.385), rw=(0.10, 0.2, -1), re=(0.8, -0.7, 0.0),
           tip=(1.0, 0.255, 0.37, 0.0, TIP), rk=(0.25, 1, 0), lk=(-0.2, 1, 0), **H.feet(r=(0.115, 0.05, -14), l=(-0.095, -0.05, 12)))

    def idle(p):
        s, c = math.sin(TAU * p), math.cos(TAU * p)
        s2 = math.sin(TAU * p * 2 + 0.7)
        nod = smooth(0.05, 0.80, p) - 1.25 * smooth(0.82, 0.88, p) + 0.25 * smooth(0.88, 0.99, p)          # สัปหงก แล้วสะดุ้ง
        d = dict(B)
        d["hip"] = (B["hip"][0] + 0.034 * s, B["hip"][1] + 0.012 * c, B["hip"][2] - 0.010 * (1 + s2) * 0.5)
        d["hrot"] = (B["hrot"][0] + 3 * s, B["hrot"][1] + 1.5 * c, B["hrot"][2] + 4.5 * s)
        d["chest"] = (B["chest"][0] - 2 * s, B["chest"][1] + 3 * nod, B["chest"][2] - 7 * s)
        d["head"] = (B["head"][0] + 3 * c, B["head"][1] - 8 + 24 * nod, B["head"][2] + 5 * s + 5 * nod)
        d["lh"] = (hang["lh"][0] - 0.030 * s, hang["lh"][1], hang["lh"][2] + 0.008 * s2)
        return d

    H.func("idle", 2.4, idle, wind=(0.25, -0.2, 0))
    B = H.freeze(mg(B, **{k: v for k, v in idle(0.0).items()}))

    # เดินก้าวยาวรีบไปทำงานให้ทัน มือซ้ายยังโหนอยู่
    sp = META["walkSpeed"]

    def move(p):
        c, s = math.cos(TAU * p), math.sin(TAU * p)
        (rf, rfr), (lf, lfr) = H.gaitfoot(p, STRIDE, 0.13, DUTY, 0.078, -5), H.gaitfoot(p + 0.5, STRIDE, 0.13, DUTY, -0.078, 5)
        b2 = math.cos(2 * TAU * (p - 0.05))
        return mg(B, hip=(-0.022 * math.sin(TAU * (p + 0.02)), 0.05, -0.085 + 0.022 * -b2), hrot=(9 * c, 13, -4 * math.sin(TAU * (p + 0.03))), chest=(-15 * c, 19 + 2.5 * b2, 5 * s),
                  head=(7 * c, -20 + 5 * math.cos(2 * TAU * (p - 0.17)), 10 - 6 * s), rh=(0.235, 0.05 - 0.15 * c, -0.40 + 0.04 * abs(c)), rw=(0.12, 1, -0.52 - 0.22 * c), re=(0.6, -1, -0.1),
                  lh=(-0.215 + 0.02 * s, 0.10 + 0.03 * c, 0.470), rf=rf, rfr=rfr, lf=lf, lfr=lfr)

    H.func("move", STEP, move, wind=(0, -sp, 0))

    # แทงร่มแบบนักฟันดาบ: ยกร่มข้างหูเล็งเป้า ทิ้งน้ำหนักขาหลัง ปลายเท้าหน้าเชิด -> พุ่งย่อยาว แขนหลังยังโหนห่วง
    w0 = pose(B, hip=(0.03, -0.06, -0.10), hrot=(-34, 0, 0), chest=(-20, 4, -4), head=(44, 4, 8), RH=(0.30, -0.02, -0.02), RW=(0.10, 1, 0.10), RE=(1, -0.5, 0.2), LH=(-0.10, 0.20, 0.47), **H.feet(r=(0.12, -0.16, -52), l=(-0.10, 0.10, 4)))
    w1 = pose(w0, hip=(0.05, -0.22, -0.19), hrot=(-52, -6, 0), chest=(-24, -4, -8), head=(66, 8, 10), RH=(0.26, -0.22, 0.13), RW=(-0.06, 1, -0.13), RE=(1, -0.7, 0.5), LH=(-0.06, 0.22, 0.46), lk=(-0.1, 1, 0.1), **H.feet(r=(0.13, -0.34, -72), l=(-0.10, 0.24, 2, -20)))
    w2 = pose(w1, hip=(0.05, -0.26, -0.22), hrot=(-56, -8, 0), RH=(0.26, -0.28, 0.14), RW=(-0.06, 1, -0.12))
    h1 = pose(w1, hip=(0.0, 0.42, -0.31), hrot=(18, 17, 0), chest=(26, 12, 4), head=(-42, -24, 4), RH=(0.10, 0.56, -0.02), RW=(-0.03, 1, -0.05), RE=(0.8, -0.3, -0.5), LH=(-0.16, -0.12, 0.46), **H.feet(r=(0.12, -0.38, -54, 30), l=(-0.09, 0.82, 3)))
    h2 = pose(h1, hip=(0, 0.48, -0.35), chest=(32, 16, 5), RH=(0.09, 0.565, -0.03), RW=(-0.03, 1, -0.07))
    H.clip("attack1", [K(0, base=B), K(0.14, "io", base=w0), K(0.30, "out", base=w1), K(0.42, "io", base=w2), K(0.50, "in", base=h1), K(0.57, "out", base=h2), K(0.70, "io", base=pose(h2, hip=(0, 0.43, -0.32))),
                       K(0.86, "io", base=pose(B, hip=(0.02, 0.10, -0.09), RH=(0.25, 0.20, -0.28), RW=(0.10, 0.8, -0.62), **H.feet(r=(0.115, -0.08, -30, 14), l=(-0.095, 0.14, 6, 0, 0.09)))), K(1.05, "io", base=B)])

    # กางร่มหมุนฟันรอบตัว: ชูร่ม -> กางพรึ่บ -> หมุนสองรอบเหมือนใบเลื่อย -> หุบ
    def turn(y, f1=0.02, out=0.34, lf=0.0):
        a = math.radians(y)
        rot = lambda r, f: (r * math.cos(a) - f * math.sin(a), r * math.sin(a) + f * math.cos(a))       # yaw+ = หันซ้าย
        p1, p2 = rot(0.05, f1), rot(-0.14, -out)
        return H.feet(r=(p1[0], p1[1], y - 8, 18), l=(p2[0], p2[1], y + 20, 30, lf))

    up = mg(B, hip=(0, -0.02, -0.14), hrot=(-24, 2, 0), chest=(-18, -2, 0), head=(30, -4, 6), rh=(0.13, 0.30, -0.02), rw=(0.10, 0.45, 1.0), re=(0.8, -0.4, -0.5), **H.feet(r=(0.12, 0.04, -28), l=(-0.12, -0.06, 0)))
    side = mg(up, hip=(0, 0.0, -0.17), chest=(-30, 9, 0), head=(26, -8, 4), rh=(0.40, 0.26, -0.10), rw=(1, 0.55, -0.10), re=(0.4, -0.8, -0.5))
    whirl = lambda y, **q: mg(side, hrot=(y, 9, 0), **{**turn(y), **q})
    H.clip("attack2", [K(0, base=B), K(0.20, "out", base=up), K(0.30, "in", base=mg(up, hip=(0, -0.02, -0.17), rh=(0.13, 0.26, -0.05)), open=(0.0,)), K(0.37, "out", base=mg(up, hip=(0, 0, -0.10), rh=(0.13, 0.33, 0.03)), open=(1.12,), spin=(0.0,)),
                       K(0.46, "io", base=mg(side, hrot=(-42, 5, 0), chest=(-34, 8, 0), rh=(0.42, 0.08, -0.12), rw=(1, 0.1, -0.05)), open=(1.0,), spin=(0.3,)),
                       K(0.56, "in", base=whirl(-20), spin=(1.0,)), K(0.76, "lin", base=whirl(360), spin=(3.4,)), K(0.96, "out", base=whirl(700), spin=(5.4,)),
                       K(1.10, "io", base=mg(side, hrot=(720, 6, 0), chest=(8, 14, 0), head=(-8, -8, 6), rh=(0.22, 0.42, -0.06), rw=(0.2, 1, 0.12), **H.feet(r=(0.12, 0.05, 710), l=(-0.12, -0.10, 726))), open=(1.0,), spin=(6.0,)),
                       K(1.24, "in", rh=(0.24, 0.32, -0.20), rw=(0.25, 0.9, -0.28), open=(0.0,)), K(1.36, "io", base=mg(B, hrot=(726, 5, 4), hip=(0.03, 0.02, -0.03), rh=(0.24, 0.26, -0.30), rw=(0.2, 0.45, -0.85), **H.feet(r=(0.115, 0.05, 706), l=(-0.095, -0.05, 732))), open=(0.0,)), K(1.5, "io", base=mg(B, hrot=(726, 5, 4), **H.feet(r=(0.115, 0.05, 706), l=(-0.095, -0.05, 732))), open=(0.0,), spin=(6.0,))])

    # โดนตี: ตัวแกว่งใต้ห่วง
    hk = mg(B, hip=(-0.03, -0.14, -0.06), hrot=(-18, -12, -8), chest=(-20, -12, 10), head=(24, -26, -16), rh=(0.36, 0.16, -0.24), rw=(0.7, 0.7, -0.3), lh=(-0.19, 0.20, 0.46))
    H.clip("hit", [K(0, base=mg(B)), K(0.07, "out", base=hk), K(0.20, "io", base=mg(hk, hip=(0.03, 0.02, -0.06), hrot=(4, 8, 6), chest=(0, 18, -8), head=(-8, 22, 8), rh=(0.27, 0.26, -0.24), rw=(0.4, 0.75, -0.55))), K(0.37, "io", base=B)])

    # ตาย: ห่วงหลุดมือจากอากาศ ร่วงกองเหมือนสูทหล่นจากไม้แขวน
    d1 = mg(B, hip=(0.02, -0.03, 0.02), hrot=(0, -4, 0), chest=(0, -8, 0), head=(0, -30, 0), lh=(-0.20, 0.06, 0.50), rh=(0.28, 0.16, -0.30), rw=(0.4, 0.8, -0.3))
    d2 = pose(d1, hip=(0.05, -0.05, -0.62), hrot=(10, 20, 4), chest=(4, 34, -4), head=(0, 34, 12), LH=(-0.26, 0.30, 0.14), LW=(0.2, 1, 0.2), RH=(0.30, 0.20, -0.24), RW=(0.8, 0.9, -0.10), rk=(0.8, 1, 0), lk=(-0.8, 1, 0), **H.feet(r=(0.17, 0.02, -30, 40), l=(-0.17, -0.06, 30, 40)))
    d3 = pose(d2, hip=(0.06, -0.10, -0.86), hrot=(16, 66, 10), chest=(6, 22, 4), head=(20, 14, 26), LH=(-0.26, 0.40, -0.05), LW=(-0.5, 1, 0.05), RH=(0.36, 0.16, -0.12), RW=(0.7, 0.9, -0.03), RE=(1, 0, 0.4), LE=(-1, 0, 0.4), RK=(1, 0.9, 0.25), LK=(-1, 0.9, 0.25),
              **H.feet(r=(0.26, -0.30, -60, 74, 0.03), l=(-0.24, -0.38, 50, 78, 0.03)))
    d4 = pose(d3, hip=(0.06, -0.12, -0.885), hrot=(18, 78, 10), chest=(4, 14, 4), head=(26, 4, 30), LH=(-0.26, 0.42, -0.07), LW=(-0.5, 1, 0.05), RH=(0.36, 0.17, -0.06), RW=(0.7, 0.9, 0.0), RK=(1, 0.9, 0.12), LK=(-1, 0.9, 0.12))
    H.clip("death", [K(0, base=B), K(0.14, "out", base=d1), K(0.44, "in", base=d2), K(0.66, "in", base=d3), K(0.78, "out", base=d4), K(1.20, "lin", base=d4)], grav={0: 1.0, 1: 1.0, 2: -1.5, 3: 1.0})

    # เกิด: ห่วงโผล่จากพื้นก่อน แล้วลากทั้งตัวขึ้นมาเหมือนหุ่นถูกแขวน
    limp = mg(B, hip=(-0.05, 0, 0.0), hrot=(0, 8, 0), chest=(0, 24, -10), head=(0, 42, 16), lh=(-0.12, 0.08, 0.54), rh=(0.22, 0.06, -0.52), rw=(0.1, 0.25, -1), **H.feet(r=(0.07, -0.06, -10, 50), l=(-0.07, -0.10, 10, 56)))
    H.clip("spawn", [K(0, base=limp, sink=(2.45,)), K(0.42, "out", base=mg(limp, sink=(0.55,))), K(0.60, "io", base=mg(limp, hip=(-0.03, 0, 0.02)), sink=(-0.04,)), K(0.70, "io", base=mg(B, hip=(0.02, 0.02, -0.12), head=(0, 26, 10), rw=(0.2, 0.7, -0.8)), sink=(0.0,)),
                     K(0.80, "out", base=mg(B, hip=(0.02, 0.0, -0.01), head=(0, -14, 4), chest=(0, 4, 0), rw=(0.2, 0.5, -0.9))), K(1.0, "io", base=B)], floor=False)
    return H


if __name__ == "__main__":
    build()
