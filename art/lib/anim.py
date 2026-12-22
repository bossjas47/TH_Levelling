"""แอนิเมชันด้วย "ชุดควบคุม": บอกว่ามือ เท้า สะโพก อาวุธอยู่ตรงไหน แล้วคำนวณข้อต่อ (IK) ให้ทุกเฟรม

พิกัดท่าทาง (r, f, u) = (ขวา, หน้า, บน) ของตัวละคร หน่วยเมตร
  hip   (r,f,u) เลื่อนสะโพกจากท่ายืน     hrot (yaw,pitch,roll) องศา  yaw+ = หันซ้าย, pitch+ = ก้มไปข้างหน้า, roll+ = เอียงขวา
  chest (yaw,pitch,roll) เทียบสะโพก      head (yaw,pitch,roll) เทียบอก
  rh/lh ตำแหน่งมือขวา/ซ้าย เทียบกึ่งกลางไหล่ (หมุนตามอก)     rw/lw ทิศอาวุธที่มือ (ปลายใบมีด)   ra/la ทิศสันมือ (ถ้าต้องคุมคมดาบ)
  re/le ทิศศอก    rf/lf ตำแหน่งข้อเท้า (เทียบจุดยืน)    rfr/lfr (yaw,pitch) เท้า pitch+ = จิกปลายเท้า   rk/lk ทิศเข่า
  fk    dict กระดูก -> (x,y,z) องศา หมุนเพิ่มตามแกนของกระดูกเอง
        หรือ '@กระดูก' -> (yaw,pitch,roll) หมุนตามแกนลำตัว (เข้าใจง่ายกว่า ใช้กับหาง ปีก ชายผ้า แขนเสริม ขากรรไกร)
"""
import math

import bpy
import numpy as np
from mathutils import Matrix

FPS = 30


def _rfu(v):
    return np.array([-v[0], -v[1], v[2]], float)


def _R(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def ypr(y, p, r):
    """yaw+ = ซ้าย, pitch+ = ก้มหน้า, roll+ = เอียงไปทางขวา"""
    return _R((0, 0, 1), y) @ _R((1, 0, 0), p) @ _R((0, 1, 0), -r)


def _n(v):
    v = np.asarray(v, float)
    m = np.linalg.norm(v)
    return v / m if m > 1e-9 else np.array([0, 0, 1.0])


def _frame(y, x):
    y = _n(y)
    x = np.asarray(x, float) - y * float(np.dot(x, y))
    if np.linalg.norm(x) < 1e-5:
        x = np.cross(y, (0.0, 0.0, 1.0) if abs(y[2]) < 0.9 else (1.0, 0, 0))
    x = _n(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def _align(a, b):
    """เมทริกซ์หมุนที่พาเวกเตอร์ a ไปทับ b ด้วยมุมน้อยที่สุด"""
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if c < -0.9999:
        return _R(_n(np.cross(a, (0.0, 0.0, 1.0) if abs(a[2]) < 0.9 else (1.0, 0, 0))), 180)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


EASE = {
    "io": lambda t: t * t * (3 - 2 * t), "lin": lambda t: t, "in": lambda t: t * t, "in3": lambda t: t ** 3,
    "out": lambda t: 1 - (1 - t) ** 2, "out3": lambda t: 1 - (1 - t) ** 3, "out5": lambda t: 1 - (1 - t) ** 5,
    "snap": lambda t: 1 - (1 - t) ** 7, "hold": lambda t: 0.0 if t < 1 else 1.0,
    "back": lambda t: 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2,
}

DEFAULT = dict(hip=(0, 0, 0), hrot=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0),
               rh=(0.30, 0.05, -0.50), lh=(-0.30, 0.05, -0.50), rw=None, lw=None, ra=None, la=None,
               re=(0.55, -0.6, -0.5), le=(-0.55, -0.6, -0.5),
               rf=(0.10, 0, 0.09), lf=(-0.10, 0, 0.09), rfr=(-8, 0), lfr=(8, 0), rk=(0.12, 1, 0), lk=(-0.12, 1, 0))


def K(t, e="io", base=None, fk=None, **kw):
    d = dict(base) if base else {}
    d.update(kw)
    return (t, e, d, fk or {})


def merge(*ds, **kw):
    o = {}
    for d in ds:
        o.update(d)
    o.update(kw)
    return o


def mirror_pose(p):
    """สลับซ้ายขวาของท่า"""
    sw = dict(rh="lh", lh="rh", rw="lw", lw="rw", ra="la", la="ra", re="le", le="re", rf="lf", lf="rf", rfr="lfr", lfr="rfr", rk="lk", lk="rk")
    o = {}
    for k, v in p.items():
        k2 = sw.get(k, k)
        if v is None:
            o[k2] = None
        elif k in ("hrot", "chest", "head"):
            o[k2] = (-v[0], v[1], -v[2])
        elif k in ("rfr", "lfr"):
            o[k2] = (-v[0], v[1])
        else:
            o[k2] = (-v[0], v[1], v[2])
    return o


class Humanoid:
    """ตัวแก้ท่าทางสำหรับโครงกระดูกมนุษย์มาตรฐานของเกม"""

    def __init__(self, rig):
        self.rig = rig
        self.scale = (rig.head("neck")[2]) / 1.42
        self.actions = []
        self.parent = {n: b[0] for n, b in rig.bones.items()}
        self.order = list(rig.bones)
        self.slide = [n for n in rig.bones if n.startswith("prop.")]

    # ---- แก้ท่า 1 เฟรม -> หมุนเพิ่ม (armature space) ต่อกระดูก
    def solve(self, c, fk=None):
        rg, s = self.rig, self.scale
        D, P = {}, {}
        hips0 = rg.head("hips")
        hp = hips0 + _rfu(c["hip"]) * s
        Dh = ypr(*c["hrot"])
        D["root"], P["root"] = np.eye(3), rg.head("root")
        D["hips"], P["hips"] = Dh, hp
        ch = c["chest"]
        half = ypr(ch[0] * 0.5, ch[1] * 0.5, ch[2] * 0.5)

        def child(n, par, Dn):
            P[n] = P[par] + D[par] @ (rg.head(n) - rg.head(par))
            D[n] = Dn

        child("spine", "hips", Dh @ half)
        child("chest", "spine", D["spine"] @ half)
        hd = c["head"]
        h2 = ypr(hd[0] * 0.4, hd[1] * 0.4, hd[2] * 0.4)
        h3 = ypr(hd[0] * 0.6, hd[1] * 0.6, hd[2] * 0.6)
        child("neck", "chest", D["chest"] @ h2)
        child("head", "neck", D["neck"] @ h3)
        Dc = D["chest"]
        mid0 = (rg.head("upperarm.L") + rg.head("upperarm.R")) / 2
        mid = P["chest"] + Dc @ (mid0 - rg.head("chest"))
        for sd, hk, wk, ek, ak in ((".R", "rh", "rw", "re", "ra"), (".L", "lh", "lw", "le", "la")):
            tgt = mid + Dc @ (_rfu(c[hk]) * s)
            child("shoulder" + sd, "chest", Dc)
            # ไหล่ขยับตามมือเล็กน้อยให้ดูมีชีวิต
            sh0 = P["shoulder" + sd] + Dc @ (rg.head("upperarm" + sd) - rg.head("shoulder" + sd))
            pull = tgt - sh0
            base = Dc @ (rg.head("upperarm" + sd) - rg.head("shoulder" + sd))
            q = _n(base + pull * 0.10)
            D["shoulder" + sd] = _align(_n(base), q) @ Dc
            child("upperarm" + sd, "shoulder" + sd, np.eye(3))
            a, b, u, l, hinge = self._ik(P["upperarm" + sd], tgt, "upperarm" + sd, "forearm" + sd, "hand" + sd, Dc @ _rfu(c[ek]))
            D["upperarm" + sd] = self._limb("upperarm" + sd, u, hinge)
            child("forearm" + sd, "upperarm" + sd, self._limb("forearm" + sd, l, hinge))
            child("hand" + sd, "forearm" + sd, D["forearm" + sd])
            w = c.get(wk)
            if w is not None and "grip" + sd in rg.bones:
                W = _n(Dc @ _rfu(w))
                g0 = _n(rg.tail("grip" + sd) - rg.head("grip" + sd))
                h0 = _n(rg.tail("hand" + sd) - rg.head("hand" + sd))
                k0 = _frame(g0, h0)
                kn = c.get(ak)
                kk = Dc @ _rfu(kn) if kn is not None else l
                if abs(float(_n(kk) @ W)) > 0.96:
                    kk = l - W * float(l @ W) + (Dc @ np.array([0, 0, -0.4]))
                D["hand" + sd] = _frame(W, kk) @ k0.T
            if "grip" + sd in rg.bones:
                child("grip" + sd, "hand" + sd, D["hand" + sd])
        for sd, fkk, rk, kk in ((".R", "rf", "rfr", "rk"), (".L", "lf", "lfr", "lk")):
            child("thigh" + sd, "hips", np.eye(3))
            tgt = _rfu(c[fkk]) * s
            pole = Dh @ _rfu(c[kk])
            a, b, u, l, hinge = self._ik(P["thigh" + sd], tgt, "thigh" + sd, "shin" + sd, "foot" + sd, pole)
            D["thigh" + sd] = self._limb("thigh" + sd, u, hinge)
            child("shin" + sd, "thigh" + sd, self._limb("shin" + sd, l, hinge))
            yw, pt = c[rk]
            child("foot" + sd, "shin" + sd, ypr(yw + c["hrot"][0] * 0.5, pt, 0))
        # กระดูกที่เหลือ (ชายเสื้อ หางม้า ฯลฯ) ตามพ่อ
        for n in self.order:
            if n not in D:
                e = fk.get("@" + n) if fk else None
                child(n, self.parent[n], D[self.parent[n]] if e is None else D[self.parent[n]] @ ypr(*e))
        # หมุนเพิ่มเฉพาะที่
        out = {}
        for n in self.order:
            p = self.parent[n]
            R0 = rg.rest[n]
            R = D[n] @ R0
            if p:
                B = (D[p] @ rg.rest[p] @ (rg.rest[p].T @ R0)).T @ R
            else:
                B = R0.T @ R
            if fk and n in fk:
                B = B @ _R((1, 0, 0), fk[n][0]) @ _R((0, 1, 0), fk[n][1]) @ _R((0, 0, 1), fk[n][2])
            out[n] = B
        loc = rg.rest["hips"].T @ (hp - hips0)
        mv = {k[4:]: np.asarray(v, float) for k, v in fk.items() if k.startswith("loc:")} if fk else None
        if self.slide:                         # กระดูกที่เลื่อนได้ (สายธนู ฯลฯ): fk "loc:ชื่อ" = เมตรตามแกนของกระดูกนั้น
            loc = {"hips": loc, **{n: (mv or {}).get(n, np.zeros(3)) for n in self.slide}}
        return out, loc

    def _limb(self, n, d, hinge):
        rg = self.rig
        y0 = _n(rg.tail(n) - rg.head(n))
        h0 = self._hinge0(n)
        return _frame(d, hinge) @ _frame(y0, h0).T

    def _hinge0(self, n):
        # แกนพับของข้อต่อในท่าพัก: แขน = ศอกพับไปข้างหน้า, ขา = เข่าพับไปข้างหลัง
        rg = self.rig
        y = _n(rg.tail(n) - rg.head(n))
        if n.startswith(("upperarm", "forearm")):
            return _n(np.cross(y, (0, -1.0, 0)))
        return _n(np.cross(y, (0, 1.0, 0)))

    def _ik(self, S_, T, up, lo, end, pole):
        rg = self.rig
        L1 = np.linalg.norm(rg.head(lo) - rg.head(up))
        L2 = np.linalg.norm(rg.head(end) - rg.head(lo))
        v = T - S_
        d = float(np.linalg.norm(v))
        d = min(max(d, abs(L1 - L2) + 1e-3), (L1 + L2) * 0.998)
        v = _n(v)
        ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
        a = math.acos(max(-1, min(1, ca)))
        p = pole - v * float(np.dot(pole, v))
        p = _n(p) if np.linalg.norm(p) > 1e-6 else _n(np.cross(v, (1.0, 0, 0)))
        u = v * math.cos(a) + p * math.sin(a)
        el = S_ + u * L1
        l = _n(S_ + v * d - el)
        hinge = np.cross(u, l)
        if np.linalg.norm(hinge) < 1e-4:
            hinge = np.cross(u, -p)
        return a, el, u, l, _n(hinge)

    # ---- คลิป
    def clip(self, name, keys, loop=False):
        """keys: รายการ K(เวลาเป็นวินาที, อีซ, **ท่า) ช่องที่ไม่ระบุใช้ค่าก่อนหน้า"""
        ks, cur, cfk = [], dict(DEFAULT), {}
        for t, e, d, fk in keys:
            cur = dict(cur)
            cur.update(d)
            cfk = dict(cfk)
            cfk.update(fk)
            ks.append((t, e, cur, cfk))
        if loop and len(ks) > 1:
            ks[-1] = (ks[-1][0], ks[-1][1], ks[0][2], ks[0][3])
        nf = max(1, round(ks[-1][0] * FPS))
        frames = []
        for f in range(nf + 1):
            t = ks[-1][0] * f / nf
            frames.append(self._sample(ks, t))
        return self.bake(name, frames)

    def func(self, name, dur, fn, loop=True):
        """fn(p) p=0..1 -> dict ท่า (และ 'fk')"""
        nf = max(1, round(dur * FPS))
        fr = []
        for f in range(nf + 1):
            p = f / nf
            d = dict(DEFAULT)
            q = dict(fn(0.0 if loop and f == nf else p))
            fk = q.pop("fk", {})
            d.update(q)
            fr.append((d, fk))
        return self.bake(name, fr)

    @staticmethod
    def _sample(ks, t):
        i = 0
        while i < len(ks) - 1 and t > ks[i + 1][0] + 1e-9:
            i += 1
        if i >= len(ks) - 1:
            return ks[-1][2], ks[-1][3]
        t0, t1 = ks[i][0], ks[i + 1][0]
        x = 0 if t1 <= t0 else (t - t0) / (t1 - t0)
        w = EASE[ks[i + 1][1]](min(max(x, 0), 1))
        a, b = ks[i][2], ks[i + 1][2]
        o = {}
        for k in b:
            va, vb = a.get(k), b[k]
            if va is None or vb is None:
                o[k] = vb if vb is not None and w > 0.01 else (va if vb is None and w < 0.99 else vb)
                continue
            va, vb = np.asarray(va, float), np.asarray(vb, float)
            if k in ("rw", "lw", "ra", "la"):
                va, vb = _n(va), _n(vb)
                c = float(np.clip(va @ vb, -1, 1))
                th = math.acos(c)
                if th < 1e-3:
                    o[k] = vb
                elif th > 3.1:
                    m = _n(np.cross(va, (0.3, 0.9, 0.2)))
                    o[k] = _n(va * math.cos(w * math.pi) + m * math.sin(w * math.pi))
                else:
                    o[k] = (math.sin((1 - w) * th) * va + math.sin(w * th) * vb) / math.sin(th)
            else:
                o[k] = va + (vb - va) * w
        fk = {}
        for n in set(ks[i][3]) | set(ks[i + 1][3]):
            fa = np.asarray(ks[i][3].get(n, (0, 0, 0)), float)
            fb = np.asarray(ks[i + 1][3].get(n, (0, 0, 0)), float)
            fk[n] = fa + (fb - fa) * w
        return o, fk

    def bake(self, name, frames):
        quats = {n: [] for n in self.order}
        locs = {}
        for c, fk in frames:
            B, loc = self.solve(c, fk)
            for n in self.order:
                q = Matrix(B[n]).to_quaternion()
                if quats[n] and quats[n][-1].dot(q) < 0:
                    q.negate()
                quats[n].append(q)
            for n, v in (loc if isinstance(loc, dict) else {"hips": loc}).items():
                locs.setdefault(n, []).append(v)
        act = write_action(self.rig.obj, name, quats, locs)
        self.actions.append(act)
        return act


class Beast(Humanoid):
    """สัตว์หลายขา / นก / งู: ลำตัวเป็นสาย ขาเป็น IK ปลายเท้าตรึงพื้น คอกับหางโค้งเป็นคลื่น

    Beast(rig, spine=["hips","spine","chest"], legs={"FL": ("fleg1.L","fleg2.L","fleg3.L"), ...}, neck=["neck","head"], jaw="jaw", tail=["tail1",...])
      ขา 1 ข้าง = (ท่อนบน, ท่อนล่าง, เท้า)  ปลายกระดูกเท้า = จุดแตะพื้น   ท่าพักต้องงอเข่าไว้เล็กน้อยเพื่อบอกทิศงอ
    ช่องท่าทาง (ขวา, หน้า, บน) เมตร / (yaw+ ซ้าย, pitch+ ก้ม, roll+ เอียงขวา) องศา
      root (r,f,u) + rrot (y,p,r)  ย้าย/หมุนทั้งตัวรวมเท้า (กระโดด ตีลังกา)
      body (r,f,u) + brot (y,p,r)  สะโพก (เท้าอยู่ที่เดิม)     chest (y,p,r) บิดลำตัวกระจายตามสันหลัง
      neck (y,p,r) กระจายตามคอ     head (y,p,r)     jaw (องศาที่อ้า,)     tail (yaw,pitch) กระจายตามหาง
      wave (ยอดคลื่น yaw, ยอดคลื่น pitch, เฟส 0..1) คลื่นไล่ตามหาง
      ชื่อขา (r,f,u,pitch) เลื่อนจุดแตะพื้นจากท่าพัก  pitch+ = ยกส้น
      fk={'@wing1.L': (y,p,r)} กระดูกอื่น ๆ"""

    def __init__(self, rig, spine, legs=None, neck=(), jaw=None, tail=()):
        self.rig, self.actions, self.scale = rig, [], 1.0
        self.parent = {n: b[0] for n, b in rig.bones.items()}
        self.order = []
        left = list(rig.bones)
        while left:
            n = next(x for x in left if self.parent[x] is None or self.parent[x] in self.order)
            self.order.append(n)
            left.remove(n)
        self.spine, self.legs, self.neck, self.jaw, self.tail = list(spine), dict(legs or {}), list(neck), jaw, list(tail)
        self.legbone, self.info = {}, {}
        for k, (a, b, c) in self.legs.items():
            S_, Kn, An = rig.head(a), rig.head(b), rig.head(c)
            u0, l0 = _n(Kn - S_), _n(An - Kn)
            line = _n(An - S_)
            pole = (Kn - S_) - line * float((Kn - S_) @ line)
            pole = _n(pole) if np.linalg.norm(pole) > 1e-4 else np.array([0, -1.0, 0])
            hinge = np.cross(u0, l0)
            hinge = _n(hinge) if np.linalg.norm(hinge) > 1e-4 else _n(np.cross(u0, -pole))
            self.info[k] = (u0, l0, pole, hinge)
            for x in (a, b, c):
                self.legbone[x] = k
        self.base = dict(root=(0, 0, 0), rrot=(0, 0, 0), body=(0, 0, 0), brot=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=(0,), tail=(0, 0), wave=(0, 0, 0))
        for k in self.legs:
            self.base[k] = (0, 0, 0, 0)

    def solve(self, c, fk=None):
        rg = self.rig
        c = {**self.base, **{k: v for k, v in c.items() if k in self.base}}
        fk = fk or {}
        D, P = {}, {}
        R = ypr(*c["rrot"])
        T = _rfu(c["root"])
        h0 = self.spine[0]
        ns, nn, nt = max(1, len(self.spine) - 1), max(1, len(self.neck) - 1), max(1, len(self.tail))
        ch, nk = np.asarray(c["chest"], float) / ns, np.asarray(c["neck"], float) / nn
        for n in self.order:
            if n in self.legbone:
                continue
            p = self.parent[n]
            if p is None:
                D[n], P[n] = R, T + R @ rg.head(n)
                continue
            P[n] = P[p] + D[p] @ (rg.head(n) - rg.head(p))
            d = D[p]
            if n == h0:
                P[n] = P[n] + d @ _rfu(c["body"])
                d = d @ ypr(*c["brot"])
            elif n in self.spine:
                d = d @ ypr(*ch)
            elif self.neck and n == self.neck[-1]:
                d = d @ ypr(*c["head"]) if len(self.neck) > 1 else d @ ypr(*c["neck"]) @ ypr(*c["head"])
            elif n in self.neck:
                d = d @ ypr(*nk)
            elif n == self.jaw:
                d = d @ ypr(0, c["jaw"][0], 0)
            elif n in self.tail:
                i = self.tail.index(n)
                w = c["wave"]
                a = 2 * math.pi * (w[2] - i * 0.16)
                g = 0.45 + 0.75 * i / nt
                d = d @ ypr(c["tail"][0] / nt + w[0] * g * math.sin(a), c["tail"][1] / nt + w[1] * g * math.sin(a + 1.1), 0)
            e = fk.get("@" + n)
            if e is not None:
                d = d @ ypr(*e)
            D[n] = d
        for k, (a, b, f) in self.legs.items():
            u0, l0, pole0, hg0 = self.info[k]
            p = self.parent[a]
            P[a] = P[p] + D[p] @ (rg.head(a) - rg.head(p))
            v = c[k]
            Rf = R @ ypr(v[4] if len(v) > 4 else 0, v[3], 0)
            toe = T + R @ (rg.tail(f) + _rfu(v[:3]))
            an = toe + Rf @ (rg.head(f) - rg.tail(f))
            _, el, u, l, hinge = self._ik(P[a], an, a, b, f, D[p] @ pole0)
            D[a] = _frame(u, hinge) @ _frame(u0, hg0).T
            D[b] = _frame(l, hinge) @ _frame(l0, hg0).T
            D[f] = Rf
            P[b] = P[a] + D[a] @ (rg.head(b) - rg.head(a))
            P[f] = P[b] + D[b] @ (rg.head(f) - rg.head(b))
        out = {}
        for n in self.order:
            p = self.parent[n]
            R0 = rg.rest[n]
            B = R0.T @ (D[p].T if p else np.eye(3)) @ D[n] @ R0
            if n in fk:
                B = B @ _R((1, 0, 0), fk[n][0]) @ _R((0, 1, 0), fk[n][1]) @ _R((0, 0, 1), fk[n][2])
            out[n] = B
        r0 = self.order[0]
        ph = self.parent[h0]
        loc = {r0: rg.rest[r0].T @ (P[r0] - rg.head(r0)),
               h0: rg.rest[h0].T @ (D[ph].T @ (P[h0] - P[ph]) - (rg.head(h0) - rg.head(ph)))}
        return out, loc

    def clip(self, name, keys, loop=False, over=None):
        """คีย์เฟรม K(วินาที, อีซ, base=ท่า, ช่อง=...)   over(p, ท่า)->ท่า ไว้เติมคลื่น/หายใจทับ"""
        ks, cur, cfk = [], dict(self.base), {}
        for t, e, d, fk in keys:
            cur = {**cur, **d}
            cfk = {**cfk, **fk}
            ks.append((t, e, cur, cfk))
        if loop and len(ks) > 1:
            ks[-1] = (ks[-1][0], ks[-1][1], ks[0][2], ks[0][3])
        nf = max(1, round(ks[-1][0] * FPS))
        fr = []
        for f in range(nf + 1):
            c, fk = self._sample(ks, ks[-1][0] * f / nf)
            if over:
                c = dict(over(f / nf, dict(c)))
                fk = {**fk, **c.pop("fk", {})}
            fr.append((c, fk))
        return self.bake(name, fr)

    def func(self, name, dur, fn, loop=True):
        nf = max(1, round(dur * FPS))
        fr = []
        for f in range(nf + 1):
            p = f / nf
            d = dict(self.base)
            q = dict(fn(0.0 if loop and f == nf else p))
            fk = q.pop("fk", {})
            d.update(q)
            fr.append((d, fk))
        return self.bake(name, fr)

    # ---- ท่าสำเร็จรูป
    def gait(self, name, dur, phases, stride=0.6, lift=0.18, duty=0.55, base=None, bob=0.03, pitch=3.0, flex=0.0, sway=3.0, nod=4.0, wave=(6, 3), jaw=0.0, toe=35, fk=None, spread=0.0):
        """เดิน/วิ่ง  phases = {"FL": 0, "BR": 0, "FR": .5, "BL": .5} (ทรอต)   วิ่งเต็มฝีเท้า = {"BL":0,"BR":.1,"FL":.5,"FR":.6} + duty .35 + flex 14"""
        b = {**self.base, **(base or {})}

        def fn(p):
            a = 2 * math.pi * p
            d = dict(b)
            for k, ph in phases.items():
                st = step((p + ph) % 1, stride, lift, duty, toe)
                o = b[k]
                d[k] = (o[0] + st[0], o[1] + st[1], o[2] + st[2], o[3] + st[3])
            d["body"] = (b["body"][0], b["body"][1], b["body"][2] + bob * math.sin(2 * a))
            d["brot"] = (b["brot"][0] + sway * math.sin(a), b["brot"][1] + pitch * math.sin(a + 0.6), b["brot"][2] + sway * 0.6 * math.cos(a))
            d["chest"] = (b["chest"][0] - sway * 1.6 * math.sin(a), b["chest"][1] + flex * math.sin(a), b["chest"][2])
            d["neck"] = (b["neck"][0], b["neck"][1] - flex * 0.6 * math.sin(a) + nod * math.sin(2 * a), b["neck"][2])
            d["jaw"] = (b["jaw"][0] + jaw * (0.5 + 0.5 * math.sin(2 * a)),)
            d["wave"] = (wave[0], wave[1], p)
            if fk:
                d["fk"] = fk(p)
            return d

        return self.func(name, dur, fn)

    def breathe(self, name, dur=2.0, base=None, amp=0.015, wave=(5, 3), look=4.0, jaw=4.0, fk=None):
        b = {**self.base, **(base or {})}

        def fn(p):
            s, c = math.sin(2 * math.pi * p), math.cos(2 * math.pi * p)
            d = dict(b)
            d["body"] = (b["body"][0], b["body"][1], b["body"][2] - amp * (0.5 + 0.5 * s))
            d["chest"] = (b["chest"][0], b["chest"][1] - 1.5 * s, b["chest"][2])
            d["neck"] = (b["neck"][0] + look * c, b["neck"][1] + 2.5 * s, b["neck"][2])
            d["jaw"] = (b["jaw"][0] + jaw * (0.5 + 0.5 * s),)
            d["wave"] = (wave[0], wave[1], p)
            if fk:
                d["fk"] = fk(p)
            return d

        return self.func(name, dur, fn)


def step(q, stride, lift, duty=0.55, toe=35):
    """ตำแหน่งเท้า 1 รอบก้าว q = 0..1 -> (r, f, u, pitch)"""
    if q < duty:
        x = q / duty
        return (0.0, stride * (0.5 - x), 0.0, toe * max(0.0, (x - 0.7) / 0.3) ** 2)
    x = (q - duty) / (1 - duty)
    e = x * x * (3 - 2 * x)
    return (0.0, stride * (-0.5 + e), lift * math.sin(math.pi * x), toe * (1 - x) - toe * 0.35 * math.sin(math.pi * x) * x)


def flap(p, amp=35, up=8, fold=22, sweep=0, bones=("wing1", "wing2", "wing3"), lag=0.12):
    """กระพือปีก: คืน fk ของปีกสองข้าง (กระดูกปีกเรียงจากโคนไปปลาย ยื่นออกด้านข้าง)"""
    o = {}
    for i, b in enumerate(bones):
        a = math.sin(2 * math.pi * (p - i * lag))
        r = (up if i == 0 else 0) + (amp if i == 0 else fold) * a
        o["@" + b + ".L"] = (sweep if i == 0 else 0, 0, r)
        o["@" + b + ".R"] = (-(sweep if i == 0 else 0), 0, -r)
    return o


class FreeRig:
    """สำหรับสัตว์ประหลาดที่ไม่ใช่มนุษย์: ระบุมุมหมุนแต่ละกระดูกตรง ๆ (แกนท้องถิ่น X=พับหน้า/หลัง)"""

    def __init__(self, rig):
        self.rig, self.actions = rig, []
        self.order = list(rig.bones)

    def func(self, name, dur, fn, loop=True):
        """fn(p)-> dict กระดูก -> (rx,ry,rz) หรือ dict(r=(..), t=(r,f,u), s=ค่าเดียว)"""
        nf = max(1, round(dur * FPS))
        quats = {n: [] for n in self.order}
        locs, scl = {}, {}
        for f in range(nf + 1):
            p = 0.0 if loop and f == nf else f / nf
            d = fn(p)
            for n in self.order:
                v = d.get(n, (0, 0, 0))
                t = None
                if isinstance(v, dict):
                    t = v.get("t")
                    if "s" in v:
                        scl.setdefault(n, [1.0] * f).append(v["s"])
                    v = v.get("r", (0, 0, 0))
                W = ypr(*v) if d.get("_world") else None
                R0 = self.rig.rest[n]
                if W is not None:
                    B = R0.T @ W @ R0
                else:
                    B = _R((1, 0, 0), v[0]) @ _R((0, 1, 0), v[1]) @ _R((0, 0, 1), v[2])
                q = Matrix(B).to_quaternion()
                if quats[n] and quats[n][-1].dot(q) < 0:
                    q.negate()
                quats[n].append(q)
                if t is not None:
                    locs.setdefault(n, [np.zeros(3)] * f).append(R0.T @ _rfu(t))
        for n in locs:
            while len(locs[n]) < nf + 1:
                locs[n].append(np.zeros(3))
        act = write_action(self.rig.obj, name, quats, locs, scl)
        self.actions.append(act)
        return act


def keyed(*keys):
    """ตัวช่วยไล่ค่าตามเวลา 0..1: keyed((0, a), (0.3, b, 'out'), (1, c)) -> ฟังก์ชัน p -> ค่า (ตัวเลขหรือ tuple)"""
    def fn(p):
        for i in range(len(keys) - 1):
            a, b = keys[i], keys[i + 1]
            if p <= b[0] or i == len(keys) - 2:
                x = 0 if b[0] <= a[0] else min(max((p - a[0]) / (b[0] - a[0]), 0), 1)
                w = EASE[b[2] if len(b) > 2 else "io"](x)
                va, vb = np.asarray(a[1], float), np.asarray(b[1], float)
                r = va + (vb - va) * w
                return tuple(r) if r.ndim else float(r)
        return keys[-1][1]
    return fn


def write_action(arm, name, quats, locs, scales=None):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=arm.name)
    st = act.layers.new("L").strips.new(type="KEYFRAME")
    cb = st.channelbag(slot, ensure=True)

    def curve(path, idx, vals):
        fc = cb.fcurves.new(path, index=idx)
        n = len(vals)
        fc.keyframe_points.add(n)
        co = np.empty((n, 2), np.float32)
        co[:, 0] = np.arange(n)
        co[:, 1] = vals
        fc.keyframe_points.foreach_set("co", co.reshape(-1))
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.update()

    for n, qs in quats.items():
        a = np.array([[q.w, q.x, q.y, q.z] for q in qs])
        if np.abs(a - a[0]).max() < 1e-5 and abs(a[0][0] - 1) < 1e-5:
            a = a[:1]
        for i in range(4):
            curve(f'pose.bones["{n}"].rotation_quaternion', i, a[:, i])
    for n, ls in locs.items():
        a = np.array(ls)
        for i in range(3):
            curve(f'pose.bones["{n}"].location', i, a[:, i])
    for n, ss in (scales or {}).items():
        for i in range(3):
            curve(f'pose.bones["{n}"].scale', i, np.array(ss))
    arm.animation_data_create()
    tr = arm.animation_data.nla_tracks.new()
    tr.name = name
    s = tr.strips.new(name, 0, act)
    s.action_slot = slot
    tr.mute = True
    return act


def pose_at(arm, act, t):
    """ตั้งท่าเพื่อถ่ายภาพตรวจ"""
    ad = arm.animation_data
    ad.action = act
    ad.action_slot = act.slots[0]
    fr = t * FPS
    bpy.context.scene.frame_set(int(fr), subframe=fr - int(fr))


def clear_pose(arm):
    if arm.animation_data:
        arm.animation_data.action = None
    for b in arm.pose.bones:
        b.matrix_basis = Matrix()
