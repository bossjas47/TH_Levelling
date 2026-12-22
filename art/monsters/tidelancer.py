"""ยักษ์เกล็ดทวน (แรงค์ S) - อัศวินยักษ์เฝ้านครจม เกราะเกล็ดดำขอบมุก หมวกทรงปากปลาน้ำลึก ผ้าคลุมเหมือนหางปลากัดขาด ถือทวนคลื่นปลายเงี่ยง

ไฟล์นี้มีตัวช่วยร่วมของเกต S ด้วย (haera pret crocolord นำไปใช้ต่อ):
  Flow   ผ้า ผม หนวด โซ่ แกว่งตามแรงเฉื่อยจริง (จำลองทับท่าที่แก้เสร็จแล้ว วนลูปได้สนิท)
  Giant  คนร่างยักษ์: เท้าไม่จมพื้น + มือซ้ายเกาะด้ามอาวุธ
  sheet  แผ่นเกราะจากตารางจุด มีขอบคนละสี   fin ครีบมีก้าน   scales แถวเกล็ดซ้อน
"""
import math
import os
import sys

import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import humanoid as HU  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

F = np.float32


# ================================================================ ตัวช่วยปั้น
def tris_of(chunks):
    return sum(sum(len(f) - 2 for f in c.f) for c in chunks)


def _border(faces):
    e = {}
    for f in faces:
        for a, b in zip(f, tuple(f[1:]) + (f[0],)):
            e[(a, b)] = 1
    return [k for k in e if (k[1], k[0]) not in e]


def sheet(P, slot, thick=0.015, trim=None, rim=(1, 1, 1, 1), both=False, ref=None, angle=42.0, col=None, w=None, inner=None, lip=None):
    """แผ่นโค้งจากตารางจุด P[แถว][คอลัมน์]  trim = ช่องสีของแถบขอบ (ช่องตารางวงนอก) rim = (บน, ล่าง, ซ้าย, ขวา) เลือกด้านที่มีขอบ
    thick = ความหนา  both = ปิดด้านในด้วย (ไม่ปิด = เห็นจากด้านนอกอย่างเดียว)  ref = จุดที่อยู่ด้านใน ใช้หันหน้าให้ถูก"""
    P = np.asarray(P, F)
    nv, nu = P.shape[:2]
    V = P.reshape(-1, 3)
    faces, fs = [], []
    for r in range(nv - 1):
        for c in range(nu - 1):
            faces.append((r * nu + c, r * nu + c + 1, (r + 1) * nu + c + 1, (r + 1) * nu + c))
            e = trim is not None and ((r == 0 and rim[0]) or (r == nv - 2 and rim[1]) or (c == 0 and rim[2]) or (c == nu - 2 and rim[3]))
            fs.append(trim if e else slot)
    N = S._vnormals(V, faces)
    if ref is not None and float((N * (V - S.v3(ref))).sum()) < 0:
        faces = [tuple(reversed(f)) for f in faces]
        N = -N
    C = np.ones((len(V), 3), F)
    if col is not None:
        C = C * np.asarray(col, F).reshape(len(V), -1)
    W = {k: np.asarray(v, F).reshape(-1) for k, v in w.items()} if w else None
    if thick > 0:
        n0 = len(V)
        V = np.concatenate([V, V - N * thick])
        C = np.concatenate([C, C * 0.62])
        if W:
            W = {k: np.concatenate([v, v]) for k, v in W.items()}
        out = list(faces)
        if both:
            out += [tuple(i + n0 for i in reversed(f)) for f in faces]
            fs += [slot if inner is None else inner] * len(faces)
        for a, b in _border(faces):
            out.append((b, a, a + n0, b + n0))
            fs.append(lip if lip is not None else (trim if trim is not None else slot))
        faces = out
    return S.Chunk(V, faces, slot, None, angle, C, W, fs)


def fin(rays, slot, thick=0.02, notch=0.35, m=4, col=(0.45, 1.0), tip=None, w=None, angle=60.0, root=1.0, fade=None):
    """ครีบ/ผ้าคลุมมีก้าน: rays = รายการก้าน แต่ละก้านคือเส้นจุดจากโคนไปปลาย  พังผืดระหว่างก้านเว้าขึ้นตาม notch (ค่าเดียวหรือรายช่อง)
    col = (ความสว่างพังผืด, ก้าน)  tip = ช่องสีแถวปลายสุด  w(u, v) -> dict น้ำหนักกระดูก (u ขวางครีบ 0..1, v โคน..ปลาย 0..1)"""
    n = len(rays)
    dense = [S.catmull(r, 25) for r in rays]
    nt = notch if hasattr(notch, "__len__") else [notch] * (n - 1)
    v = np.linspace(0, 1, m)
    at = lambda D, q: np.stack([np.interp(q, np.linspace(0, 1, 25), D[:, i]) for i in range(3)], -1)
    cols, light, U = [], [], []
    for i in range(n):
        cols.append(at(dense[i], v))
        light.append(col[1])
        U.append(i / (n - 1))
        if i < n - 1:
            q = v * (1 - nt[i])
            cols.append((at(dense[i], q) + at(dense[i + 1], q)) / 2)
            light.append(col[0])
            U.append((i + 0.5) / (n - 1))
    P = np.stack(cols, 1)                                    # (แถว, คอลัมน์, 3)
    nv, nu = P.shape[:2]
    faces = [(r * nu + c, r * nu + c + 1, (r + 1) * nu + c + 1, (r + 1) * nu + c) for r in range(nv - 1) for c in range(nu - 1)]
    N = S._vnormals(P.reshape(-1, 3), faces).reshape(nv, nu, 3)
    h = np.zeros((nv, nu, 1), F)
    for c in range(nu):
        h[:, c, 0] = thick * (0.5 if c % 2 == 0 else 0.14) * np.linspace(1, 0.45, nv)
    h[-1] = 0
    h[:, 0] = h[:, -1] = 0
    n0 = nv * nu
    V = np.concatenate([(P + N * h).reshape(-1, 3), (P - N * h).reshape(-1, 3)])
    fs = [(tip if tip is not None and f[0] // nu == nv - 2 and False else slot) for f in faces]
    fall = faces + [tuple(i + n0 for i in reversed(f)) for f in faces]
    C = np.ones((nv, nu), F) * np.asarray(light, F)[None, :]
    C *= np.linspace(root, 1.0, nv)[:, None]
    if fade is not None:
        C *= np.asarray([fade(x) for x in v], F)[:, None]
    C = np.repeat(np.concatenate([C.reshape(-1)] * 2)[:, None], 3, 1)
    W = None
    if w is not None:
        uu, vv = np.meshgrid(np.asarray(U, F), v.astype(F))
        W = {k: np.concatenate([np.broadcast_to(a, uu.shape).reshape(-1).astype(F)] * 2) for k, a in w(uu, vv).items()}
    # โคนเปิด: ปิดด้วยแถบแคบ
    for c in range(nu - 1):
        fall.append((c + 1, c, c + n0, c + 1 + n0))
    fs = fs * 2 + [slot] * (nu - 1)
    return S.Chunk(V, fall, slot, None, angle, C, W, fs)


def scales(rows, n, slot, arc=(0, 360), drop=0.03, keel=0.10, shade=(0.42, 1.0), notch=0.75, trim=None, angle=30.0, bones=None):
    """เกล็ดซ้อนเป็นแถว: rows = [(ขอบบน dict(c, r, dir), ขอบล่าง dict), ...]  n = จำนวนเกล็ดต่อแถว (แถวสลับฟันปลา)
    ปลายเกล็ดแหลมยื่น drop ตามแกน นูนสันกลาง keel   คืนรายการ Chunk แถวละชิ้น"""
    out = []
    full = abs(arc[1] - arc[0]) >= 359.9
    for ri, (top, bot) in enumerate(rows):
        seg = 2 * n
        a0, a1 = math.radians(arc[0]), math.radians(arc[1])
        off = 0.5 * (ri % 2) if full else 0.0
        m = seg if full else seg + 1
        th = a0 + (a1 - a0) * (np.arange(m) + 2 * off) / seg
        peak = (np.arange(m) % 2 == 1) if full or ri % 2 == 0 else (np.arange(m) % 2 == 0)
        V, C = [], []
        for k, g in enumerate((top, bot)):
            r = g["r"] if hasattr(g["r"], "__len__") else (g["r"], g["r"])
            f = np.where(peak, 1 + keel, 1.0) if k else np.where(peak, 1 + keel * 0.5, 1.0)
            z = np.where(peak, 0.0, drop) if k else np.zeros(m)
            loc = np.stack([r[0] * np.cos(th) * f, r[1] * np.sin(th) * f, np.zeros(m)], -1)
            ax = S.v3(g.get("dir", (0, 0, 1)))
            R = S.basis_from_dir(ax, g.get("up", (0, -1, 0))) if "dir" in g else np.eye(3, dtype=F)
            loc[:, 2] += z * (1 if k else 0)
            V.append(loc @ R.T + S.v3(g["c"]))
            C.append(np.where(peak, 1.0, notch) * shade[k])
        V = np.concatenate(V)
        C = np.repeat(np.concatenate(C)[:, None], 3, 1)
        faces = []
        for i in range(m if full else m - 1):
            j = (i + 1) % m
            faces.append((i, j, m + j, m + i))
        N = S._vnormals(V, faces)
        cen = (S.v3(top["c"]) + S.v3(bot["c"])) / 2
        if float((N * (V - cen)).sum()) < 0:
            faces = [tuple(reversed(f)) for f in faces]
        W = None
        if bones:
            tb, bb = bones[ri]
            W = {}
            for part, b in ((slice(0, m), tb), (slice(m, 2 * m), bb)):
                for nme, ww in (b.items() if isinstance(b, dict) else [(b, 1.0)]):
                    W.setdefault(nme, np.zeros(2 * m, F))[part] = ww
        out.append(S.Chunk(V, faces, slot, None, angle, C, W))
    return out


def land(sc, p, d, off=0.0):
    """วางจุดบนผิวก้อนปั้น: ยิงจาก p ไปทิศ d จนชนผิว แล้วถอยออก off"""
    p, d = np.asarray(p, float), A._n(d)
    for _ in range(40):
        h = float(sc.dist(np.asarray([p], F))[0])
        p = p + d * h * 0.8
        if abs(h) < 5e-4:
            break
    return tuple(p - d * off)


def land_many(sc, P, Dn, off=0.0):
    """land() ทีละหลายรังสีพร้อมกัน"""
    P, Dn = np.asarray(P, float), np.asarray(Dn, float)
    Dn = Dn / np.linalg.norm(Dn, axis=-1, keepdims=True)
    for _ in range(40):
        h = sc.dist(P.astype(F)).astype(float)
        P = P + Dn * h[:, None] * 0.8
        if np.abs(h).max() < 5e-4:
            break
    return P - Dn * (off if np.ndim(off) == 0 else np.asarray(off, float)[:, None])


def tight(ch, eps=6e-5):
    """รวมจุดที่ซ้อนกันที่ปลายแหลมของ S.lathe / S.pipe (ไลบรารีทิ้งหน้าแบนไว้) ลดสามเหลี่ยมโดยรูปทรงเท่าเดิม"""
    if ch.n is not None:
        return ch
    key = np.round(np.asarray(ch.v, float) / eps).astype(np.int64)
    rep = np.arange(len(key))
    from collections import defaultdict
    cell = defaultdict(list)
    for i, k in enumerate(map(tuple, key)):
        hit = -1
        for dx in (0, -1, 1):
            for dy in (0, -1, 1):
                for dz in (0, -1, 1):
                    for j in cell.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        if float(np.abs(ch.v[i] - ch.v[j]).max()) < eps:
                            hit = j
                            break
                    if hit >= 0:
                        break
                if hit >= 0:
                    break
            if hit >= 0:
                break
        if hit >= 0:
            rep[i] = hit
        else:
            cell[k].append(i)
    if (rep == np.arange(len(rep))).all():
        return ch
    used = np.unique(rep)
    new = np.full(len(rep), -1)
    new[used] = np.arange(len(used))
    faces, fs = [], []
    for i, f in enumerate(ch.f):
        g = []
        for j in f:
            a = int(new[rep[j]])
            if a not in g:
                g.append(a)
        if len(g) >= 3:
            faces.append(tuple(g))
            fs.append(ch.fslot[i] if ch.fslot else ch.slot)
    w = {k: v[used] for k, v in ch.w.items()} if ch.w else None
    return S.Chunk(ch.v[used], faces, ch.slot, None, ch.angle, ch.c[used], w, fs)


def lathe(*a, **k):
    """S.lathe ที่หันหน้าออกเสมอ (โปรไฟล์ไล่ลงล่างแล้วไลบรารีกลับหน้าเข้าใน) และรวมจุดปลายแหลมให้แล้ว"""
    c = tight(S.lathe(*a, **k))
    o = c.v.mean(0)
    vol = 0.0
    for f in c.f:
        for i in range(1, len(f) - 1):
            vol += float(np.dot(c.v[f[0]] - o, np.cross(c.v[f[i]] - o, c.v[f[i + 1]] - o)))
    if vol < 0:
        c.f = [tuple(reversed(f)) for f in c.f]
    return c


def spike(p, back, up, w, l, h, slots=(21, 3)):
    """เกล็ดสันหลังทรงพีระมิดลู่หลัง 4 หน้า"""
    p, back, up = np.asarray(p, float), A._n(back), A._n(up)
    x = np.array((1.0, 0, 0))
    V = [p - back * l * 0.45, p + x * w, p + back * l * 0.55, p - x * w, p + back * l * 0.62 + up * h]
    fc = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    cen = np.mean(V, 0)
    fc = [f if float(np.cross(np.asarray(V[f[1]]) - V[f[0]], np.asarray(V[f[2]]) - V[f[0]]) @ (np.mean([V[i] for i in f], 0) - cen)) > 0 else f[::-1] for f in fc]
    return S.Chunk(V, fc, slots[1], None, 10, fslot=[slots[0], slots[1], slots[1], slots[0]])


def chain_w(names, x):
    """น้ำหนักกระดูกต่อเนื่อง: x = ตำแหน่งตามความยาว 0..1 (อาร์เรย์) -> dict ชื่อ -> น้ำหนัก"""
    k = len(names)
    q = np.clip(np.asarray(x, float) * k - 0.5, 0, k - 1)
    return {b: np.clip(1 - np.abs(q - i), 0, 1) for i, b in enumerate(names)}


def web_w(chains, at):
    """น้ำหนักผืนผ้าที่มีกระดูกหลายสาย: chains = รายการสายกระดูก, at = ตำแหน่ง u ของแต่ละสาย"""
    def fn(u, v):
        o = {}
        for i, ch in enumerate(chains):
            w = np.ones_like(u)
            if i > 0:
                w = np.minimum(w, np.clip((u - at[i - 1]) / (at[i] - at[i - 1]), 0, 1))
            if i < len(chains) - 1:
                w = np.minimum(w, np.clip((at[i + 1] - u) / (at[i + 1] - at[i]), 0, 1))
            for b, a in chain_w(ch, v).items():
                o[b] = o.get(b, 0) + a * w
        return o
    return fn


# ================================================================ แรงเฉื่อยของผ้า ผม หนวด
def _yaw_of(D):
    a = math.atan2(D[1, 0], D[0, 0]) if math.hypot(D[0, 0], D[1, 0]) > 0.15 else 0.0
    return A._R((0, 0, 1), math.degrees(a))


def _cr(a, b):
    """ผลคูณไขว้แบบตรงไปตรงมา (np.cross ช้ากว่านี้หลายเท่ากับอาร์เรย์เล็ก ๆ)"""
    o = np.empty(np.broadcast_shapes(a.shape, b.shape))
    ax, ay, az, bx, by, bz = a[..., 0], a[..., 1], a[..., 2], b[..., 0], b[..., 1], b[..., 2]
    o[..., 0], o[..., 1], o[..., 2] = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
    return o


def _len(v):
    return np.sqrt((v * v).sum(-1, keepdims=True))


def _align_many(a, b):
    v = _cr(a, b)
    c = np.maximum((a * b).sum(-1), -0.98)
    K = np.zeros((len(a), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -v[:, 2], v[:, 1], -v[:, 0]
    K[:, 1, 0], K[:, 2, 0], K[:, 2, 1] = v[:, 2], -v[:, 1], v[:, 0]
    return np.eye(3) + K + (K @ K) / (1 + c)[:, None, None]


def _ortho(R):
    x = R[..., 0] / np.maximum(_len(R[..., 0]), 1e-9)
    y = R[..., 1] - x * (x * R[..., 1]).sum(-1, keepdims=True)
    y = y / np.maximum(_len(y), 1e-9)
    return np.stack([x, y, _cr(x, y)], -1)


def thin(qs, deg):
    """ลดคีย์: ช่วงที่ต่างจากการไล่ตรง ๆ ไม่ถึง deg องศา แทนด้วยค่าที่ไล่ตรง ตัวบีบไฟล์จะตัดคีย์กลางทิ้งเอง"""
    lim, i, n = math.radians(deg), 0, len(qs)
    while i < n - 2:
        j = i + 2
        while j < n and all(2 * math.acos(min(1.0, abs(qs[i].slerp(qs[j], (k - i) / (j - i)).dot(qs[k])))) < lim for k in range(i + 1, j)):
            j += 1
        j -= 1
        for k in range(i + 1, j):
            qs[k] = qs[i].slerp(qs[j], (k - i) / (j - i))
        i = j
    return qs


class Flow:
    """ผสมกับ A.Humanoid / A.Beast: กระดูกที่ลงทะเบียนด้วย hang() จะแกว่งเองทุกคลิป  self.wind = ลมคงที่ (x, y, z) ม./วิ ตั้งก่อนสั่งคลิป"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.dyn, self.caps, self.links, self.over = [], [], [], {}
        self.wind, self.gust, self.calm, self.limp, self._loop, self._lev = (0, 0, 0), None, 1.0, None, False, None
        self.floor = 0.03
        self.rested = {}
        self.slack = 0.5                                              # ความหนืดที่เหลือตอนหมดแรง (limp) เทียบปกติ
        self.sub, self.cyc = 5, 5                                     # ก้าวย่อยต่อเฟรม / รอบอุ่นเครื่องของคลิปวน
        ok, left = [], list(self.rig.bones)
        while left:
            n = next(x for x in left if self.rig.bones[x][0] is None or self.rig.bones[x][0] in ok)
            ok.append(n)
            left.remove(n)
        self.topo = ok

    def hang(self, bones, stiff=20.0, hang=20.0, damp=5.0, drift=0.12, phase=0.0, rad=0.03, limit=60.0, ground=None, hit=None, ref=None, spill=None, firm=False):
        """bones = สายกระดูกจากโคนไปปลาย  stiff ดึงกลับรูปเดิมเทียบกระดูกแม่ / hang ห้อยตามแรงโน้มถ่วง / damp หนืด / drift ไหลเอื่อย
        limit = องศาที่งอได้มากสุดเทียบกระดูกแม่  (ทุกค่าใส่ค่าเดียวหรือ (โคน, ปลาย))
        ground = ระยะลอยจากพื้นของแกนกระดูก (รัศมีหาง)  hit = กลุ่มแคปซูลที่ชน เช่น ("leg",)  None = ทุกอัน
        ref = วัดทิศพักเทียบกระดูกนี้แทนกระดูกแม่ (โคมห้อยใต้แขนที่ชูขึ้นเหนือหัว)
        spill = ทิศ (x, y) ที่ชายผ้าแผ่ออกเมื่อกองถึงพื้น  firm = ไม่อ่อนแรงตาม self.limp (หางที่คีย์ท่าไว้)"""
        self.dyn.append(dict(bones=list(bones), stiff=stiff, hang=hang, damp=damp, drift=drift, phase=phase, rad=rad, limit=limit, ground=ground, hit=hit, ref=ref, spill=spill, firm=firm))
        self._lev = None
        return self

    def solid(self, a, b, r, pa=None, pb=None, tag=""):
        """แคปซูลกันทะลุ: จากหัวกระดูก a ถึงหัวกระดูก b (หรือจุดพัก pa/pb ที่ติดกับกระดูกนั้น)"""
        rg = self.rig
        self.caps.append((a, np.asarray(pa if pa is not None else rg.head(a), float) - rg.head(a), b, np.asarray(pb if pb is not None else rg.head(b), float) - rg.head(b), r, tag))
        return self

    def tie(self, ca, cb, slack=1.12):
        """กันผ้าฉีก: ระยะระหว่างสองสายที่ชั้นเดียวกันยาวสุด = slack x ระยะพัก"""
        self.links.append((ca, cb, slack))
        return self

    def clip(self, name, keys, loop=False, **kw):
        self._loop = loop
        return super().clip(name, keys, loop, **kw)

    def func(self, name, dur, fn, loop=True):
        self._loop = loop
        return super().func(name, dur, fn, loop)

    # ---- หมุน/ตำแหน่งโลกของทุกกระดูกจากผล solve
    def world(self, B, loc, c=None):
        rg = self.rig
        L = loc if isinstance(loc, dict) else {"hips": loc}
        D, P = {}, {}
        for n in self.topo:
            p = rg.bones[n][0]
            R0 = rg.rest[n]
            Dp = D[p] if p else np.eye(3)
            P[n] = (P[p] + Dp @ (rg.head(n) - rg.head(p))) if p else rg.head(n).copy()
            if n in L:
                P[n] = P[n] + Dp @ (R0 @ np.asarray(L[n], float))
            f = self.over.get(n)
            D[n] = f(D, P, c) if f and c is not None else Dp @ R0 @ np.asarray(B[n]) @ R0.T
        return D, P

    def _prep(self):
        rg = self.rig
        lev = []
        for ci, ch in enumerate(self.dyn):
            k = len(ch["bones"])
            for l, n in enumerate(ch["bones"]):
                if len(lev) <= l:
                    lev.append([])
                g = lambda v: v if not hasattr(v, "__len__") else v[0] + (v[1] - v[0]) * l / max(1, k - 1)
                p = rg.bones[n][0]
                d = rg.tail(n) - rg.head(n)
                lev[l].append((ci, n, p, rg.head(n) - rg.head(p), A._n(d), float(np.linalg.norm(d)), g(ch["stiff"]), g(ch["hang"]), g(ch["damp"]), g(ch["drift"]), ch["phase"], g(ch["rad"]), math.radians(g(ch["limit"])), g(ch["ground"]) if ch.get("ground") is not None else g(ch["rad"]) * 0.5, [1.0 if ch.get("hit") is None or c[5] in ch["hit"] else 0.0 for c in self.caps], ch.get("ref") or p, ch.get("spill") or (0, 0), float(bool(ch.get("firm")))))
        out = []
        for l, it in enumerate(lev):
            col = lambda i: np.array([x[i] for x in it], float)
            o = dict(ci=[x[0] for x in it], n=[x[1] for x in it], p=[x[2] for x in it], off=np.array([x[3] for x in it]), d0=np.array([x[4] for x in it]), L=col(5)[:, None],
                     ka=col(6)[:, None], kb=col(7)[:, None], c=col(8)[:, None], amp=col(9), ph=col(10), rad=col(11), lim=col(12), gr=col(13), hit=np.array([x[14] for x in it], float).reshape(len(it), -1), q=[x[15] for x in it], sp=np.array([(*x[16], 0.0) for x in it], float), fm=col(17)[:, None])
            if l:
                pc = lev[l - 1]
                o["par"] = np.array([[x[0] for x in pc].index(ci) for ci in o["ci"]])
            lk = []
            for a, b, s in self.links:
                if a in o["ci"] and b in o["ci"]:
                    i, j = o["ci"].index(a), o["ci"].index(b)
                    ti, tj = rg.tail(o["n"][i]), rg.tail(o["n"][j])
                    lk.append((i, j, float(np.linalg.norm(ti - tj)) * s))
            o["lk"] = lk
            out.append(o)
        self._lev = out

    def _run(self, G, loop):
        if self._lev is None:
            self._prep()
        LV, sub = self._lev, self.sub
        nf = len(G)
        dt = 1.0 / (A.FPS * sub)
        cyc = self.cyc if loop else 0
        seq = (list(range(nf - 1)) * cyc + [nf - 1]) if loop else ([0] * 40 + list(range(nf)))
        roots = LV[0]
        base0 = np.array([[P[n] for n in roots["n"]] for D, P in G])
        Dpar0 = np.array([[D[p] for p in roots["q"]] for D, P in G])
        Y = np.array([_yaw_of(D[self.topo[1] if len(self.topo) > 1 else self.topo[0]]) for D, P in G])
        cap = None
        if self.caps:
            cap = (np.array([[P[a] + D[a] @ oa for a, oa, b, ob, r, _ in self.caps] for D, P in G]),
                   np.array([[P[b] + D[b] @ ob for a, oa, b, ob, r, _ in self.caps] for D, P in G]), np.array([c[4] for c in self.caps]))
        dur = (nf - 1) / A.FPS
        turns = max(1, round(dur / 2.2))
        keyed = [np.array([[D[p].T @ D[n] for n, p in zip(o["n"], o["p"])] for D, P in G]) for o in LV]        # ท่าที่คีย์ไว้ของกระดูกในสาย (หางฟาด ฯลฯ)
        still = [float(np.abs(k - np.eye(3)).max()) < 1e-6 for k in keyed]
        X, V, rec = [None] * len(LV), [None] * len(LV), []
        still0 = None
        if not loop and not self.gust and not self.limp:               # ท่าเริ่มเหมือนคลิปก่อน: ใช้สภาพที่นิ่งแล้วต่อได้เลย
            still0 = (base0[0].round(4).tobytes(), Dpar0[0].round(4).tobytes(), tuple(self.wind), self.floor, *(k[0].round(4).tobytes() for k in keyed))
            if still0 in self.rested:
                X, V = ([v.copy() for v in w] for w in self.rested[still0])
                seq, still0 = list(range(nf)), None
        Dd = [None] * len(LV)
        steps = len(seq)
        for i in range(steps):
            if still0 is not None and i == 40:
                self.rested[still0] = ([v.copy() for v in X], [v.copy() for v in V])
            a = seq[max(i - 1, 0)]
            b = seq[i]
            if loop and i and b == 0 and a == nf - 2:
                a, b = nf - 2, nf - 1                       # เฟรมสุดท้าย = เฟรมแรก
            for s in range(sub):
                t = (s + 1) / sub
                f = a + (b - a) * t
                ph = 2 * math.pi * (turns * f / max(nf - 1, 1) if loop else f / A.FPS / 2.2 + (i < steps - nf) * (i - 40) / A.FPS / 2.2)
                bs = base0[a] * (1 - t) + base0[b] * t
                Dp = _ortho(Dpar0[a] * (1 - t) + Dpar0[b] * t)
                y = _ortho(Y[a] * (1 - t) + Y[b] * t)
                wd = np.asarray(self.wind, float)
                if self.gust:
                    wd = wd + np.asarray(self.gust(f / A.FPS), float)
                km = float(self.limp(f / A.FPS)) if self.limp else 1.0        # ผ้าหมดแรง: ลดความแข็ง เหลือแต่แรงโน้มถ่วง
                if cap:
                    ca, cb = cap[0][a] * (1 - t) + cap[0][b] * t, cap[1][a] * (1 - t) + cap[1][b] * t
                for l, o in enumerate(LV):
                    if l:
                        q = o["par"]
                        bs = pb[q] + np.einsum("mij,mj->mi", pD[q], o["off"])
                        Dp = pD[q]
                    if not still[l]:
                        Dp = Dp @ _ortho(keyed[l][a] * (1 - t) + keyed[l][b] * t)
                    dA = np.einsum("mij,mj->mi", Dp, o["d0"])
                    dB = o["d0"] @ y.T
                    if X[l] is None:
                        X[l] = bs + o["L"] * dA
                        V[l] = np.zeros_like(X[l])
                    e = ph + o["ph"] - l * 0.85
                    fl = np.stack([np.sin(e), 0.7 * np.sin(e * 1.0 + 1.3), 0.35 * np.cos(e * 1.0)], -1) * o["amp"][:, None] * self.calm + wd
                    x = X[l]
                    kv = km + (1 - km) * o["fm"]
                    acc = o["ka"] * kv * (bs + o["L"] * dA - x) + o["kb"] * (2.6 - 1.6 * kv) * (bs + o["L"] * dB - x) - o["c"] * (self.slack + (1 - self.slack) * kv) * (V[l] - fl)
                    v = V[l] + acc * dt
                    xn = x + v * dt
                    for i1, j1, mx in o["lk"]:
                        d = xn[j1] - xn[i1]
                        g = float(np.linalg.norm(d))
                        if g > mx:
                            d = d / g * (g - mx) * 0.5
                            xn[i1] += d
                            xn[j1] -= d
                    if cap:
                        ab = cb - ca
                        u = np.clip(((xn[:, None] - ca[None]) * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-9)[None], 0, 1)
                        d = xn[:, None] - (ca[None] + ab[None] * u[..., None])
                        g = np.linalg.norm(d, axis=-1)
                        pen = np.maximum(cap[2][None] + o["rad"][:, None] - g, 0) * o["hit"]
                        xn = xn + (d / np.maximum(g, 1e-6)[..., None] * pen[..., None]).sum(1)
                    if self.floor is not None:
                        xn[:, 2] = np.maximum(xn[:, 2], self.floor + o["gr"])
                    dn = xn - bs
                    dn = dn / np.maximum(_len(dn), 1e-9)
                    ca_ = (dn * dA).sum(-1)
                    lim = np.minimum(o["lim"] * (2.2 - 1.2 * kv[:, 0]), np.maximum(o["lim"], 2.1)) if km < 1 else o["lim"]        # หมดแรงแล้วพับได้มากขึ้น
                    bad = ca_ < np.cos(lim)
                    if bad.any():                            # งอเกินข้อ: ดึงกลับมาที่ขอบกรวย
                        q = dn - dA * ca_[:, None]
                        q = q / np.maximum(_len(q), 1e-9)
                        dn = np.where(bad[:, None], dA * np.cos(lim)[:, None] + q * np.sin(lim)[:, None], dn)
                    if self.floor is not None:                # พื้นชนะทุกข้อจำกัด: ชายผ้าที่ยาวเกินแผ่ราบไปกับพื้น
                        zl = np.clip((self.floor + o["gr"] - bs[:, 2]) / o["L"][:, 0], -1, 0.95)
                        low = dn[:, 2] < zl
                        if low.any():
                            sw = o["sp"] @ y.T
                            hz = np.where((o["sp"] != 0).any(1)[:, None], dn[:, :2] * 0.35 + sw[:, :2], dn[:, :2] + dA[:, :2] * 0.05)
                            hz = hz / np.maximum(_len(hz), 1e-6) * np.sqrt(1 - zl * zl)[:, None]
                            dn = np.where(low[:, None], np.concatenate([hz, zl[:, None]], 1), dn)
                    xn = bs + o["L"] * dn
                    V[l] = np.clip((xn - x) / dt, -30, 30)
                    X[l] = xn
                    pD = _align_many(dA, dn) @ Dp
                    pb = bs
                    Dd[l] = pD
            if i >= steps - nf:
                rec.append({n: Dd[l][k].copy() for l, o in enumerate(LV) for k, n in enumerate(o["n"])})
        if loop:
            rec[-1] = rec[0]
        return rec

    def bake(self, name, frames):
        rg = self.rig
        sol = [self.solve(c, fk) for c, fk in frames]
        G = [self.world(B, loc, c) for (B, loc), (c, fk) in zip(sol, frames)]
        dyn = self._run(G, self._loop) if self.dyn else [{}] * len(G)
        quats, locs = {n: [] for n in self.topo}, {}
        for (B, loc), (D, P), dd in zip(sol, G, dyn):
            D = {**D, **dd}
            for n in self.topo:
                p = rg.bones[n][0]
                R0 = rg.rest[n]
                b = R0.T @ (D[p].T if p else np.eye(3)) @ D[n] @ R0
                q = Matrix(b).to_quaternion()
                if quats[n] and quats[n][-1].dot(q) < 0:
                    q.negate()
                quats[n].append(q)
            for n, v in (loc if isinstance(loc, dict) else {"hips": loc}).items():
                locs.setdefault(n, []).append(v)
        soft = {n for ch in self.dyn for n in ch["bones"]}
        for n in quats:
            thin(quats[n], 0.6 if n in soft else 0.15)
        act = A.write_action(rg.obj, name, quats, locs)
        self.actions.append(act)
        self.wind, self.gust, self.calm, self.limp, self.floor = (0, 0, 0), None, 1.0, None, 0.03
        return act


class Giant(Flow, A.Humanoid):
    """คนร่างยักษ์  rf/lf = (ขวา, หน้า, ยกสูงจากพื้น) ฝ่าเท้าแนบพื้นเองทุกมุมเท้า
    two = 0..1 มือซ้ายเกาะด้ามอาวุธของมือขวา  gd = ระยะตามด้ามจากมือขวาไปทางปลาย (หน่วยท่าทาง)
    slide = เลื่อนอาวุธไปทางปลายในกำมือขวา (+ ยืดระยะแทง, - จับใกล้ใบ)"""

    def __init__(self, rig, toe=0.3, heel=0.1):
        super().__init__(rig)
        self.sole = (float(rig.head("foot.L")[2]), toe, heel)

    TURN = (("rw", "ra"), ("lw", "la"))                             # คู่ทิศที่ต้องหมุนไปด้วยกัน (แกนด้าม, ทิศนิ้ว)

    def _sample(self, ks, t):
        """เหมือนไลบรารี แต่ทิศด้ามกับทิศนิ้วไล่เป็นการหมุนเดียว: แยกไล่แล้วสองทิศวิ่งมาทับกันกลางทาง มือจะพลิกในเฟรมเดียว"""
        o, fk = A.Humanoid._sample(ks, t)
        i = 0
        while i < len(ks) - 1 and t > ks[i + 1][0] + 1e-9:
            i += 1
        if i < len(ks) - 1:
            t0, t1 = ks[i][0], ks[i + 1][0]
            w = A.EASE[ks[i + 1][1]](min(max((t - t0) / (t1 - t0) if t1 > t0 else 0, 0), 1))
            a, b = ks[i][2], ks[i + 1][2]
            for m, n in self.TURN:
                if any(d.get(k) is None for d in (a, b) for k in (m, n)):
                    continue
                F0, F1 = A._frame(a[m], a[n]), A._frame(b[m], b[n])
                ax, an = Matrix(F1 @ F0.T).to_quaternion().to_axis_angle()
                if an > math.pi:
                    ax, an = -ax, 2 * math.pi - an
                F = np.array(Matrix.Rotation(an * w, 3, ax)) @ F0
                o[m], o[n] = F[:, 1], F[:, 0]
            if all(float(d.get("two") or 0) > 0.5 and d.get("la") is not None and d.get("ra") is not None for d in (a, b)):
                def turn(d):                                         # มุมของนิ้วซ้ายรอบด้าม วัดจากนิ้วขวา
                    v = A._frame(d["rw"], d["ra"]).T @ np.asarray(d["la"], float)
                    return math.atan2(v[2], v[0])
                p, r = turn(a), turn(b)
                r = p + (r - p + math.pi) % (2 * math.pi) - math.pi
                f = p + (r - p) * w
                o["la"] = A._frame(o["rw"], o["ra"]) @ np.array((math.cos(f), 0, math.sin(f)))
        return o, fk

    def pose(self, base=None, **kw):
        """ท่าเต็มจาก base + ช่องที่เปลี่ยน  ช่องตัวใหญ่ = พิกัดโลก (ขวา, หน้า, สูงจากพื้น): RH LH ตำแหน่งข้อมือ  RW LW RA LA RE LE ทิศ"""
        up = {k: kw.pop(k) for k in list(kw) if k in ("RH", "LH", "RW", "LW", "RA", "LA", "RE", "LE")}
        d = A.merge(A.DEFAULT, base or {}, kw)
        if up:
            q = dict(d)
            for k in ("two", "gd", "slide"):
                q.pop(k, None)
            D, P = self.world(*A.Humanoid.solve(self, q))
            rg, Dc = self.rig, D["chest"]
            mid = P["chest"] + Dc @ ((rg.head("upperarm.L") + rg.head("upperarm.R")) / 2 - rg.head("chest"))
            for k, v in up.items():
                x = A._rfu(v)
                d[k.lower()] = tuple(A._rfu(Dc.T @ (x * self.scale - mid)) / self.scale if k in ("RH", "LH") else A._rfu(Dc.T @ x))
        return d

    def solve(self, c, fk=None):
        c = dict(c)
        s = self.scale
        h, a, b = self.sole
        for k, r in (("rf", "rfr"), ("lf", "lfr")):
            p = math.radians(c[r][1])
            v = c[k]
            c[k] = (v[0], v[1], v[2] + max(h * math.cos(p) + a * math.sin(p), h * math.cos(p) - b * math.sin(p), h * 0.4) / s)
        w = float(c.pop("two", 0) or 0)
        gd = float(c.pop("gd", 0.5) or 0) * s
        sl = float(c.pop("slide", 0) or 0) * s
        rg = self.rig

        def out(r):
            if "grip.R" not in rg.bones:
                return r
            return r[0], {"hips": r[1], "grip.R": rg.rest["grip.R"].T @ (A._n(rg.tail("grip.R") - rg.head("grip.R")) * sl)}

        if w < 0.01:
            return out(super().solve(c, fk))
        free, lw0 = np.asarray(c["lh"], float), c.get("lw")
        W = A._n(c["rw"])
        c["lw"] = tuple(W) if lw0 is None or w > 0.99 else tuple(A._n(np.asarray(lw0, float) * (1 - w) + W * w))
        c["lh"] = tuple(np.asarray(c["rh"], float) + W * gd / s)
        for _ in range(3):
            D, P = self.world(*super().solve(c, fk))
            W3 = D["grip.R"] @ A._n(rg.tail("grip.R") - rg.head("grip.R"))
            g = P["grip.R"] + W3 * gd
            t = g - D["hand.L"] @ (rg.head("grip.L") - rg.head("hand.L"))
            mid0 = (rg.head("upperarm.L") + rg.head("upperarm.R")) / 2
            mid = P["chest"] + D["chest"] @ (mid0 - rg.head("chest"))
            q = A._rfu(D["chest"].T @ (t - mid)) / s
            c["lh"] = tuple(free * (1 - w) + q * w)
        return out(super().solve(c, fk))


def march(h, name, dur, base, stride=0.8, lift=0.12, duty=0.6, lean=8, bob=0.03, sway=0.02, twist=8, roll=3, width=0.13, toe=38, over=None, sink=0.03):
    """เดิน/วิ่งแบบเท้าไม่ลื่น: ช่วงแตะพื้นเท้าเคลื่อนความเร็วคงที่  ความเร็วจริง = stride x scale / (duty x dur)   over(p, ท่า) -> ท่า"""
    b = A.merge(A.DEFAULT, base)

    def fn(p):
        d = dict(b)
        a = 2 * math.pi * p
        for k, r, x, q in (("rf", "rfr", width, p), ("lf", "lfr", -width, (p + 0.5) % 1)):
            _, f, u, pt = A.step(q % 1, stride, lift, duty, toe)
            d[k] = (x, f + 0.02, u)
            d[r] = ((-6 if x > 0 else 6), pt if q % 1 > 0.08 else pt - 14 * (1 - (q % 1) / 0.08))
        # น้ำหนักลงเท้าที่รับ: สะโพกต่ำสุดหลังแตะพื้น สูงสุดกลางก้าว
        d["hip"] = (b["hip"][0] + sway * math.sin(a), b["hip"][1] + 0.02, b["hip"][2] - sink + bob * math.sin(2 * a - 0.9))
        d["hrot"] = (twist * math.cos(a), lean, roll * math.sin(a))
        d["chest"] = (b["chest"][0] - twist * 1.7 * math.cos(a), b["chest"][1] + lean * 0.3 + 1.5 * math.sin(2 * a), -roll * 1.2 * math.sin(a))
        d["head"] = (b["head"][0] + twist * 0.7 * math.cos(a), b["head"][1] - lean * 1.1, 0)
        return over(p, d) if over else d

    return h.func(name, dur, fn)


# ================================================================ ยักษ์เกล็ดทวน
NAME = "tidelancer"
PAL = {1: "#30455a", 2: "#0c0e14", 3: "#8f9ca8", 4: "#d8cdb8", 5: "#315d74", 6: "#1f2833", 7: "#4a6072", 20: "#283848", 21: "#8c9bab", 24: "#58d0ff"}

BONES = HU.human_bones(2.75, shoulder=0.212, hip=0.108, arm=1.07, leg=1.02, neck=0.9, extra=False)
J = {n: np.array(b[1]) for n, b in BONES.items()}
HZ = float(J["head"][2])
GROW, HEAD = 1.07, 0.88                                       # ขยายทั้งตัว / ย่อหัว
CAPE = {"C": [(0, 0.235, 2.13), (0, 0.42, 1.62), (0, 0.56, 1.10), (0, 0.68, 0.60), (0, 0.80, 0.12)]}
for _s, _x in (("L", 1), ("R", -1)):
    CAPE[_s] = [(0.33 * _x, 0.19, 2.13), (0.46 * _x, 0.35, 1.62), (0.58 * _x, 0.47, 1.10), (0.70 * _x, 0.58, 0.60), (0.82 * _x, 0.68, 0.14)]
for _s, _p in CAPE.items():
    BONES.update(HU.tail_bones("chest", _p, "cape" + _s))
CREST = [(0, 0.02, HZ + 0.36), (0, 0.20, HZ + 0.44), (0, 0.42, HZ + 0.45), (0, 0.66, HZ + 0.40)]
BONES.update(HU.tail_bones("head", CREST, "crest"))
BONES.update(HU.tail_bones("hips", [(0, -0.20, 1.53), (0, -0.27, 1.20), (0, -0.30, 0.80)], "apron"))
BONES["fing.L"] = ("hand.L", tuple(J["hand.L"] + (0.075, -0.004, -0.076)), tuple(J["hand.L"] + (0.10, -0.004, -0.16)))
BONES["thumb.L"] = ("hand.L", tuple(J["hand.L"] + (0.02, -0.055, -0.03)), tuple(J["hand.L"] + (0.05, -0.095, -0.09)))
CHAINS = {k: [f"cape{k}{i + 1}" for i in range(4)] for k in CAPE}


def lame(S0, d, out, s0, L, r0, r1, slot, trim, thick=0.02, half=105, point=0.05, bulge=0.02, nu=7, nv=3, ry=1.0, rim=(0.04, 0.14)):
    """แผ่นเกราะซ้อนแบบกุ้งรอบแกนแขน: S0 จุดไหล่ d ทิศแขน out ทิศหลังแผ่น  ขอบล่างแหลมกลาง"""
    d, out = A._n(d), A._n(out)
    out = A._n(out - d * float(out @ d))
    e3 = np.cross(d, out)
    us = np.concatenate([[0], np.linspace(rim[0], 1 - rim[0], nu - 2), [1]])
    vs = np.concatenate([np.linspace(0, 1 - rim[1], nv - 1), [1]])
    P = np.zeros((nv, nu, 3))
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            ph = math.radians((2 * u - 1) * half)
            c = abs(2 * u - 1)
            r = r0 + (r1 - r0) * v ** 0.8 + bulge * math.sin(math.pi * v)
            P[j, i] = np.asarray(S0) + d * (s0 + L * v + point * (1 - c ** 1.4) * v) + (out * math.cos(ph) + e3 * math.sin(ph) * ry) * r
    return sheet(P, slot, thick, trim, rim=(0, 1, 1, 1), ref=np.asarray(S0) + d * (s0 + L * 0.5))


def wing(lead, trail, slot, trim, camber=0.05, n=6, thick=0.02, inner=6, up=(0, 0, 1), chord=(0, 0.08, 0.38, 0.70, 0.93, 1)):
    """แผ่นเกราะทรงปีกกระเบน: เส้นขอบหน้า/หลังบรรจบที่ปลาย มีขอบตัดสีทั้งสองข้าง"""
    a, b = S.catmull(lead, n), S.catmull(trail, n)
    P = np.zeros((n, len(chord), 3))
    for i in range(n):
        s = i / (n - 1)
        for j, c in enumerate(chord):
            P[i, j] = a[i] * (1 - c) + b[i] * c + np.asarray(up, float) * camber * math.sin(math.pi * c) * (1 - s ** 2)
    ref = (a[0] + b[0]) / 2 - np.asarray(up, float) * 1.0
    return sheet(P, slot, thick, trim, rim=(0, 0, 1, 1), both=True, inner=inner, ref=ref)


def weapon():
    """ทวนคลื่น: ปั้นตั้งขึ้น +Z คมหัน -Y ด้ามที่จุดกำเนิด  คืนรายการชิ้น"""
    z0 = 1.40
    o = [(-0.052, 0.0), (-0.125, 0.050), (-0.250, 0.105), (-0.350, 0.235), (-0.372, 0.420), (-0.285, 0.315), (-0.200, 0.290), (-0.128, 0.335), (-0.092, 0.450),
         (-0.126, 0.575), (-0.070, 0.700), (-0.088, 0.820), (-0.040, 0.960), (0.0, 1.230), (0.036, 0.985), (0.126, 0.830), (0.052, 0.880), (0.058, 0.705), (0.162, 0.505), (0.064, 0.570), (0.068, 0.370), (0.205, 0.125), (0.076, 0.205), (0.046, 0.0)]
    out = [S.slab(o, 0.050, 21, "yz", 0.018, (0, 0, z0), edge=3),
           S.slab([(-0.026, 0.10), (0.0, 0.02), (0.026, 0.12), (0.012, 0.54), (0.0, 0.84), (-0.014, 0.52)], 0.064, 24, "yz", 0.008, (0, 0, z0)),
           S.pipe([(0, 0, -1.20), (0, 0, z0 + 0.02)], 0.030, 6, 6),
           lathe([(0.032, -0.10), (0.064, -0.05), (0.070, 0.02), (0.044, 0.09)], 20, 7, (0, 0, z0 - 0.02), fslots=[3, 20, 3]),
           lathe([(0.030, -0.02), (0.050, 0.0), (0.030, 0.02)], 3, 6, (0, 0, 0.62)),
           lathe([(0.030, -0.02), (0.050, 0.0), (0.030, 0.02)], 3, 6, (0, 0, -0.42)),
           lathe([(0.030, 0.06), (0.054, 0.0), (0.0, -0.26)], 21, 6, (0, 0, -1.22))]
    out.append(S.slab([(0.0, -0.09), (0.080, -0.060), (0.150, 0.020), (0.195, 0.150), (0.105, 0.030), (0.0, 0.0), (-0.105, 0.030), (-0.195, 0.150), (-0.150, 0.020), (-0.080, -0.060)], 0.040, 21, "yz", 0.010, (0, 0, -1.26), edge=3))   # สมอเล็กท้ายด้าม
    return out


def build_mesh():
    m = M.Model(NAME, PAL, ao=0.6, ao_scale=1.7)
    cnt = {}

    def add(tag, ch, **kw):
        for c in (ch if isinstance(ch, list) else [ch]):
            c = tight(c)
            m.add(c, **kw)
            cnt[tag] = cnt.get(tag, 0) + tris_of([c]) * (2 if kw.get("mir") else 1)

    def clay(tag, sc, tris, **kw):
        m.sculpt(sc, tris=tris, **kw)
        cnt[tag] = cnt.get(tag, 0) + tris_of(m.chunks[-1:])

    z = HZ
    U, E, W = J["upperarm.L"], J["forearm.L"], J["hand.L"]
    # ---- ร่างใต้เกราะ (ช่วงอกไม่ต้องปั้น)
    body = HU.body_sculpt(BONES, 6, voxel=0.021, muscle=1.10, slim=1.05, waist=0.95, parts={"arms", "legs", "neck"}, adapt=0.35)
    body.add(S.ell((0, 0.0, 1.64), (0.200, 0.150, 0.20)), 0.08, "spine")
    body.add(S.ell((0, 0.005, 1.50), (0.22, 0.165, 0.13)), 0.07, "hips")
    clay("body", body, 400)
    # ---- เกราะอกสองชั้น สันกลางเหมือนท้องปลา ชายเป็นตัววี
    lo = S.Sculpt(20, voxel=0.021, adapt=0.35, wsoft=0.04)
    lo.add(S.ell((0, 0.015, 2.00), (0.330, 0.228, 0.28)), 0.06, "chest")
    lo.add(S.ell((0, -0.205, 1.90), (0.032, 0.065, 0.20), (6, 0, 0)), 0.05, "chest")
    lo.cut(S.halfspace((0, 0, 1.735), (0.50, 0, 1)), 0.006)
    lo.cut(S.halfspace((0, 0, 1.735), (-0.50, 0, 1)), 0.006)
    lo.cut(S.halfspace((0, 0, 2.10), (0, 0, -1)), 0.006)
    clay("cuirass", lo, 150)
    up = S.Sculpt(20, voxel=0.020, adapt=0.35, wsoft=0.04)
    up.add(S.ell((0, 0.010, 2.060), (0.366, 0.248, 0.230)), 0.06, "chest")
    up.add(S.ell((0, 0.030, 2.180), (0.330, 0.170, 0.095)), 0.06, "chest")
    up.add(S.box((0.135, -0.185, 2.055), (0.135, 0.040, 0.150), 0.03, (10, 0, -24)), 0.05, "chest", mir=True)       # หน้าอกเป็นระนาบ ไม่ใช่กล้ามเนื้อ
    up.add(S.cone((0, -0.275, 2.150), (0, -0.300, 1.880), 0.020, 0.030), 0.05, "chest")
    up.cut(S.halfspace((0, 0, 1.845), (0.62, 0, 1)), 0.006)
    up.cut(S.halfspace((0, 0, 1.845), (-0.62, 0, 1)), 0.006)
    clay("cuirass", up, 240)
    ed = [land(up, (x, -0.6, 1.862 + 0.62 * x), (0, 1, 0), 0.004) for x in (0.0, 0.10, 0.21, 0.30)]
    add("cuirass", S.pipe(ed, 0.015, 3, 4, 4), bone="chest", mir=True)
    for i in range(3):                                        # เหงือกเรืองแสงข้างอก
        add("glow", S.slab([(-0.070, -0.012), (0.045, 0.018), (0.070, 0.004), (-0.030, -0.020)], 0.03, 24, "yz").xform(S.rot_xyz((-26, 0, 0)), (0.330 - 0.014 * i, -0.055 + 0.010 * i, 1.960 - 0.060 * i)), bone="chest", mir=True)
    # ---- เกล็ดหน้าท้อง
    rows = [(dict(c=(0, 0, 1.86 - 0.095 * i), r=(0.245 - 0.012 * i, 0.185 - 0.010 * i)), dict(c=(0, 0, 1.730 - 0.090 * i), r=(0.256 - 0.012 * i, 0.198 - 0.010 * i))) for i in range(2)]
    add("scale", scales(rows, 9, 1, drop=0.04, keel=0.07, bones=[({"chest": 0.4, "spine": 0.6}, "spine"), ("spine", {"spine": 0.5, "hips": 0.5})]))
    # ---- เกล็ดคลุมบ่าและหลัง + คอเสื้อเกราะ
    rows = [(dict(c=(0, 0.02, 2.275), r=(0.200, 0.160)), dict(c=(0, 0.03, 2.140), r=(0.360, 0.262))), (dict(c=(0, 0.03, 2.17), r=(0.330, 0.235)), dict(c=(0, 0.045, 1.965), r=(0.385, 0.305)))]
    add("scale", scales(rows, 8, 1, arc=(-22, 202), drop=0.05, keel=0.06), bone="chest")
    th = np.radians(np.linspace(-58, 238, 12))
    P = [[(rx * math.cos(t), 0.012 + ry * math.sin(t), zz + ups * (0.5 + 0.5 * math.sin(t))) for t in th] for rx, ry, zz, ups in ((0.180, 0.150, 2.21, 0.0), (0.198, 0.180, 2.285, 0.045), (0.206, 0.190, 2.305, 0.055))]
    add("collar", sheet(P, 20, 0.02, trim=3, rim=(0, 1, 0, 0), ref=(0, 0.01, 2.2)), bone="chest")
    # ---- หมวกทรงปลาน้ำลึก: กะโหลก ปากบน สันคิ้ว เบ้าตา คาง
    i0 = len(m.chunks)
    he = S.Sculpt(20, voxel=0.0165, adapt=0.3)
    he.add(S.ell((0, 0.045, z + 0.200), (0.155, 0.215, 0.152)), 0.03, "head")
    he.add(S.ell((0, -0.160, z + 0.232), (0.116, 0.245, 0.066), (11, 0, 0)), 0.05, "head")
    he.add(S.ell((0.082, -0.150, z + 0.292), (0.034, 0.185, 0.026), (13, 0, 17)), 0.012, "head", mir=True)
    he.cut(S.ell((0.112, -0.215, z + 0.238), (0.040, 0.085, 0.024), (14, 0, 26)), 0.008, mir=True)
    he.cut(S.box((0, -0.29, z + 0.092), (0.24, 0.26, 0.082), 0.0, (6, 0, 0)), 0.012)
    he.add(S.ell((0, -0.125, z - 0.018), (0.106, 0.190, 0.042), (-13, 0, 0)), 0.02, "head")
    he.add(S.cone((0.140, 0.060, z + 0.125), (0.090, -0.150, z + 0.005), 0.044, 0.038), 0.03, "head", mir=True)
    clay("helm", he, 500, field=False)
    clay("helm", S.Sculpt(2, voxel=0.02).add(S.ell((0, -0.020, z + 0.105), (0.120, 0.160, 0.112)), 0.01, "head"), 60, field=False)
    add("glow", S.slab([(-0.075, -0.024), (-0.020, 0.008), (0.060, 0.030), (0.045, 0.004), (-0.010, -0.018)], 0.05, 24, "yz").xform(S.rot_xyz((4, 0, -30)), (0.094, -0.212, z + 0.246)), bone="head", mir=True)
    for a, l, w in ((12, 0.080, 0.017), (33, 0.165, 0.022), (58, 0.090, 0.017), (80, 0.115, 0.018)):       # เขี้ยวบน
        t = math.radians(a)
        add("fang", lathe([(w, 0.02), (0.0, -l)], 4, 5, (0.106 * math.sin(t), -0.150 - 0.225 * math.cos(t), z + 0.182 + 0.012 * math.cos(t)), axis=(-0.10 * math.sin(t), 0.12, 1)), bone="head", mir=True)
    add("fang", S.pipe([(0.092, -0.190, z + 0.010), (0.142, -0.262, z + 0.100), (0.132, -0.250, z + 0.262)], (0.028, 0.022, 0.002), 4, 5, 4), bone="head", mir=True)
    add("fang", lathe([(0.015, -0.01), (0.0, 0.085)], 4, 5, (0.036, -0.292, z + 0.030)), bone="head", mir=True)
    base = [(0.142, -0.02, z + 0.245), (0.158, 0.03, z + 0.165), (0.152, 0.03, z + 0.085), (0.132, 0.00, z + 0.000)]
    tip = [(0.225, 0.30, z + 0.400), (0.300, 0.37, z + 0.205), (0.265, 0.30, z + 0.010), (0.175, 0.14, z - 0.090)]
    add("gill", fin([[b, tuple((np.array(b) + t) / 2 + (0.03, 0, 0.0)), t] for b, t in zip(base, tip)], 5, 0.022, 0.42, 3, root=0.6), bone="head", mir=True)
    # ---- ยอดหมวกปัดหลังเหมือนครีบกระโดง
    base = [(0, -0.300, z + 0.280), (0, -0.190, z + 0.318), (0, -0.060, z + 0.340), (0, 0.065, z + 0.345), (0, 0.165, z + 0.315), (0, 0.230, z + 0.260), (0, 0.255, z + 0.190)]
    tip = [(0, -0.245, z + 0.420), (0, 0.000, z + 0.600), (0, 0.250, z + 0.755), (0, 0.560, z + 0.830), (0, 0.920, z + 0.740), (0, 0.980, z + 0.470), (0, 0.700, z + 0.250)]
    ry = [[b, tuple(np.array(b) * 0.55 + np.array(t) * 0.45 + (0, -0.03, 0.065)), t] for b, t in zip(base, tip)]
    cw = lambda u, v: chain_w(["head", "crest1", "crest2", "crest3"], v * (0.25 + 0.75 * u))
    add("crest", fin(ry, 5, 0.036, [0.3, 0.28, 0.35, 0.3, 0.5, 0.35], 4, w=cw, root=0.55))
    for c in m.chunks[i0:]:                                   # หัวเล็กลงเทียบตัว = ดูสูงใหญ่ขึ้น
        c.v = (c.v - F((0, 0.02, z))) * F(HEAD) + F((0, 0.02, z))
    # ---- เกราะไหล่ทรงปีกกระเบน ซ้ายใหญ่ ขวาสั้นให้แขนทวนขยับ
    k = np.array([-1.0, 1, 1])
    lead = [(0.150, -0.175, 2.225), (0.370, -0.285, 2.225), (0.660, -0.215, 2.320), (0.980, 0.170, 2.530)]
    trail = [(0.150, 0.215, 2.270), (0.370, 0.310, 2.245), (0.620, 0.300, 2.325), (0.980, 0.170, 2.530)]
    add("pauldron", wing(lead, trail, 20, 3, 0.150), bone="shoulder.L")
    lead = [(0.150, -0.175, 2.220), (0.345, -0.262, 2.215), (0.540, -0.185, 2.275), (0.720, 0.130, 2.400)]
    trail = [(0.150, 0.215, 2.265), (0.345, 0.288, 2.240), (0.520, 0.268, 2.285), (0.720, 0.130, 2.400)]
    add("pauldron", wing([np.array(p) * k for p in lead], [np.array(p) * k for p in trail], 20, 3, 0.140), bone="shoulder.R")
    for sx, L in ((1, [(-0.10, 0.33, 0.175, 0.252, 0.065, 0.02, {"shoulder": 0.5, "upperarm": 0.5}), (0.15, 0.22, 0.175, 0.208, 0.06, 0.01, {"upperarm": 1})]),
                  (-1, [(-0.10, 0.31, 0.165, 0.228, 0.060, 0.02, {"shoulder": 0.4, "upperarm": 0.6}), (0.13, 0.20, 0.160, 0.190, 0.05, 0.01, {"upperarm": 1})])):
        sd = ".L" if sx > 0 else ".R"
        for s0, ln, r0, r1, pt, bg, bn in L:
            add("pauldron", lame(U * (sx, 1, 1), (0.7071 * sx, 0, -0.7071), (0.7071 * sx, 0, 0.7071), s0, ln, r0, r1, 20, 3, 0.022, 112, pt, bg), bone={k_ + sd: v for k_, v in bn.items()})
    ry = [[b, tuple((np.array(b) + t) / 2 + q), t] for b, q, t in (((0.270, 0.05, 2.360), (-0.02, 0.02, 0.02), (0.310, 0.17, 2.780)), ((0.370, 0.03, 2.375), (-0.02, 0.02, 0.02), (0.510, 0.20, 2.880)), ((0.480, 0.03, 2.390), (-0.02, 0.02, 0.03), (0.700, 0.24, 2.820)), ((0.590, 0.05, 2.420), (-0.02, 0.02, 0.03), (0.840, 0.26, 2.690)))]
    add("spine", fin(ry, 5, 0.034, 0.45, 3, root=0.6), bone="shoulder.L")
    # ---- ปลอกแขนมีครีบคม + มือ
    d = A._n(W - E)
    pt = lambda t: E + (W - E) * t
    wob = lambda t: 1 + 0.10 * abs(math.sin(2 * t))
    add("arm", S.loft([dict(c=pt(0.02), r=0.112, dir=d, wob=wob), dict(c=pt(0.10), r=0.128, dir=d, wob=wob), dict(c=pt(0.45), r=0.098, dir=d, wob=wob), dict(c=pt(0.94), r=0.072, dir=d)], 20, 9), bone="forearm.L", mir=True)
    add("arm", S.loft([dict(c=pt(0.76), r=0.080, dir=d, wob=wob), dict(c=pt(0.82), r=0.094, dir=d, wob=wob), dict(c=pt(0.90), r=0.076, dir=d, wob=wob)], 3, 9), bone="forearm.L", mir=True)
    o = A._n(np.array([0.45, 0.85, 0.45]) - d * float(np.dot((0.45, 0.85, 0.45), d)))
    ry = [[tuple(pt(t) + o * 0.08), tuple(pt(t) + o * (0.08 + l * 0.5) - d * l * 0.25), tuple(pt(t) + o * (0.08 + l) - d * l * 0.75)] for t, l in ((0.12, 0.32), (0.38, 0.24), (0.62, 0.17), (0.84, 0.10))]
    add("arm", fin(ry, 7, 0.030, 0.55, 3, root=0.6), bone="forearm.L", mir=True)
    b = np.array([0.7071, 0, 0.7071])
    y = np.array([0, 1.0, 0])
    for sx in (1, -1):
        sd = ".L" if sx > 0 else ".R"
        q = lambda along, back, side: tuple((W + d * along + b * back + y * side) * (sx, 1, 1))
        fb = "fing.L" if sx > 0 else "hand.R"
        ha = S.Sculpt(1, voxel=0.0125, adapt=0.35)
        ha.add(S.ell(q(0.075, 0.034, -0.004), (0.046, 0.076, 0.072), (0, 45 * sx, 0)), 0.02, "hand" + sd)
        ha.add(S.cone(W * (sx, 1, 1), q(0.05, 0.02, 0), 0.046, 0.05), 0.02, "hand" + sd)
        for i, f in enumerate((-0.066, -0.022, 0.024, 0.066)):
            r = 1.0 if 0 < i < 3 else 0.9
            ha.add(S.cone(q(0.125, 0.040, f), q(0.168 * r, 0.000, f), 0.026, 0.023), 0.006, fb)
            ha.add(S.cone(q(0.168 * r, 0.000, f), q(0.128 * r, -0.056, f), 0.023, 0.017), 0.006, fb)
            ha.add(S.cone(q(0.128 * r, -0.056, f), q(0.070, -0.072, f), 0.017, 0.006), 0.006, fb)
        ha.add(S.cone(q(0.040, 0.010, -0.070), q(0.086, -0.036, -0.088), 0.025, 0.021), 0.012, "thumb.L" if sx > 0 else "hand.R")
        ha.add(S.cone(q(0.086, -0.036, -0.088), q(0.128, -0.052, -0.066), 0.021, 0.007), 0.008, "thumb.L" if sx > 0 else "hand.R")
        clay("hand", ha, 175, field=False)
    # ---- เข็มขัด เกล็ดคลุมต้นขา ชายผ้าหน้า
    add("belt", S.loft([dict(c=(0, 0, 1.515), r=(0.262, 0.205)), dict(c=(0, 0, 1.555), r=(0.276, 0.220)), dict(c=(0, 0, 1.590), r=(0.250, 0.194))], 3, 14), bone="hips")
    add("belt", lathe([(0.090, -0.02), (0.084, 0.025), (0.050, 0.036), (0.0, 0.046)], 20, 9, (0, -0.215, 1.555), axis=(0, -1, 0.1), fslots=[3, 20, 24]), bone="hips")
    rows = [(dict(c=(0.150, 0.0, 1.560), r=(0.130, 0.190)), dict(c=(0.158, 0, 1.385), r=(0.180, 0.222))), (dict(c=(0.158, 0, 1.45), r=(0.155, 0.200)), dict(c=(0.166, 0, 1.225), r=(0.202, 0.240))),
            (dict(c=(0.166, 0, 1.29), r=(0.178, 0.218)), dict(c=(0.172, 0, 1.055), r=(0.222, 0.256)))]
    bn = [({"hips": 0.85, "thigh.L": 0.15}, {"hips": 0.6, "thigh.L": 0.4}), ({"hips": 0.6, "thigh.L": 0.4}, {"hips": 0.35, "thigh.L": 0.65}), ({"hips": 0.35, "thigh.L": 0.65}, {"hips": 0.15, "thigh.L": 0.85})]
    add("tasset", scales(rows, 7, 1, arc=(-122, 118), drop=0.06, keel=0.07, bones=bn), mir=True)
    ry = [[(x, -0.205, 1.53), (x * 1.15, -0.275, 1.20), (x * 1.5, -0.30, 0.78 + dz)] for x, dz in ((-0.115, 0.16), (-0.04, 0.02), (0.045, -0.06), (0.12, 0.12))]
    add("apron", fin(ry, 5, 0.024, [0.22, 0.3, 0.18], 5, w=lambda u, v: chain_w(["hips", "apron1", "apron2"], v), root=0.5))
    # ---- หน้าแข้ง เข่า ครีบน่อง รองเท้าเกราะ
    keel = lambda t: 1 + 0.17 * math.exp(-((t - 1.5 * math.pi) / 0.30) ** 2)
    add("leg", S.loft([dict(c=(0.148, -0.030, 0.845), r=(0.112, 0.120), wob=keel), dict(c=(0.150, -0.005, 0.66), r=(0.122, 0.136), wob=keel), dict(c=(0.151, 0.006, 0.40), r=(0.096, 0.108), wob=keel), dict(c=(0.152, 0.014, 0.15), r=(0.092, 0.104), wob=keel)], 20, 10), bone="shin.L", mir=True)
    kn = S.Sculpt(3, voxel=0.018, adapt=0.35)
    kn.add(S.ell((0.147, -0.090, 0.875), (0.082, 0.070, 0.090)), 0.02, "shin.L", mir=True)
    kn.add(S.cone((0.147, -0.120, 0.890), (0.147, -0.175, 1.050), 0.042, 0.006), 0.03, "shin.L", mir=True)
    clay("leg", kn, 110, field=False)
    ry = [[(0.150, 0.105, zz), (0.158, 0.19, zz + 0.03), (0.166, 0.13 + l, zz + dz)] for zz, l, dz in ((0.74, 0.23, 0.14), (0.60, 0.27, 0.08), (0.46, 0.20, 0.04), (0.34, 0.10, 0.02))]
    add("leg", fin(ry, 7, 0.028, 0.5, 3, root=0.6), bone="shin.L", mir=True)
    bo = S.Sculpt(1, voxel=0.018, adapt=0.35)
    bo.add(S.ell((0.154, -0.005, 0.075), (0.090, 0.130, 0.090)), 0.02, "foot.L", mir=True)
    bo.add(S.ell((0.158, -0.155, 0.045), (0.094, 0.160, 0.062), (-6, 0, 0)), 0.04, "foot.L", mir=True)
    bo.cut(S.halfspace((0, 0, 0), (0, 0, 1)), 0.004)
    clay("boot", bo, 160, field=False)
    for dx, l in ((-0.052, 0.10), (0.004, 0.13), (0.058, 0.09)):
        add("boot", lathe([(0.030, 0.0), (0.024, l * 0.6), (0.0, l + 0.03)], 7, 5, (0.158 + dx, -0.265, 0.040), axis=(dx * 1.5, -1, -0.10)), bone="foot.L", mir=True)
    # ---- ผ้าคลุมหางปลากัด + สันเกล็ดกลางหลัง + จุดเรืองปลายก้าน
    ln = [1.55, 1.88, 1.72, 2.02, 1.88, 2.04, 1.74, 1.98, 1.42]
    cape = lambda u, l, v: (u * (0.34 + 0.66 * v ** 1.15), 0.195 + 0.055 * (1 - u * u) + 0.60 * v - 0.14 * abs(u) * v + 0.05 * math.sin(math.pi * v), 2.165 - l * v)
    ry = [[cape(i / 4 - 1, l, v) for v in (0, 0.25, 0.5, 0.75, 1.0)] for i, l in enumerate(ln)]
    ww = web_w([["chest"] + CHAINS["R"], ["chest"] + CHAINS["C"], ["chest"] + CHAINS["L"]], (0.1, 0.5, 0.9))
    add("cape", fin(ry, 5, 0.034, [0.30, 0.42, 0.26, 0.34, 0.50, 0.30, 0.40, 0.48], 7, col=(0.38, 1.0), w=ww, root=0.45))
    for i, l in enumerate(ln):
        u, v = i / 4 - 1, 0.86
        p, q = np.array(cape(u, l, v)), np.array(cape(u, l, v + 0.05))
        ch = lathe([(0.0, -0.055), (0.020, 0.0), (0.0, 0.055)], 24, 4, tuple(p + (0, 0.012, 0)), axis=tuple(q - p))
        w = {b_: float(np.asarray(a_).reshape(-1)[0]) for b_, a_ in ww(np.array([(u + 1) / 2]), np.array([v])).items()}
        add("glow", ch, bone={b_: a_ for b_, a_ in w.items() if a_ > 0.01})
    for i in range(7):                                        # สันเกล็ดกลางผ้าคลุม: ว่าวนูนสี่หน้า
        v = 0.05 + 0.105 * i
        p, q = np.array(cape(0, 1.88, v)), np.array(cape(0, 1.88, v + 0.05))
        r = 1.0 - 0.085 * i
        t = A._n(q - p)
        n = A._n(np.cross((1.0, 0, 0), t))
        n = n if n[1] > 0 else -n
        at = lambda x, l, h: p + np.array((x * r, 0, 0)) + t * l * r + n * (h * r + 0.012)
        V = [at(0, -0.050, 0.02), at(-0.105, -0.010, 0.0), at(0, 0.175, 0.045), at(0.105, -0.010, 0.0), at(0, 0.020, 0.075)]
        w = {b_: float(np.asarray(a_).reshape(-1)[0]) for b_, a_ in ww(np.array([0.5]), np.array([v])).items()}
        fc = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
        if float(np.cross(V[1] - V[0], V[4] - V[0]) @ n) < 0:
            fc = [f[::-1] for f in fc]
        add("scute", S.Chunk(V, fc, 3, None, 10, fslot=[21, 3, 3, 21]), bone={b_: a_ for b_, a_ in w.items() if a_ > 0.01})
    for sx in (-1, 1):
        add("belt", lathe([(0.066, -0.02), (0.058, 0.022), (0.0, 0.040)], 3, 8, (0.250 * sx, 0.220, 2.160), axis=(0.30 * sx, 0.85, 0.45), fslots=[3, 24]), bone="chest")
    # ---- ทวน
    for c in weapon():
        add("lance", HU.hold(c, BONES, ".R"), bone="grip.R")
    print("ชิ้นส่วน", cnt, "รวม", sum(cnt.values()))
    return m


def grown(bones, g):
    """ขยายโครงกระดูกทั้งชุด (ปั้นที่ขนาดออกแบบ แล้วค่อยขยายตอนผูกกระดูก)"""
    return {n: (p, tuple(v * g for v in h), tuple(v * g for v in t)) for n, (p, h, t) in bones.items()}


def animate(g):
    """คลิปทั้งหมด  หน่วยท่าทาง x g.scale = เมตร"""
    K = A.K
    leg = lambda *n: None
    for side in ("L", "R"):
        g.solid("thigh." + side, "shin." + side, 0.17)
        g.solid("shin." + side, "foot." + side, 0.14)
    g.solid("hips", "chest", 0.23)
    for i, (k, ph) in enumerate((("R", 0.0), ("C", 0.7), ("L", 1.4))):
        g.hang(CHAINS[k], stiff=(46, 26), hang=(18, 16), damp=(7, 5), drift=(0.10, 0.36), phase=ph, rad=0.05, limit=(46, 34))
    g.tie(0, 1).tie(1, 2)
    g.hang(["crest1", "crest2", "crest3"], stiff=(240, 150), hang=0, damp=(14, 11), drift=(0.06, 0.30), phase=2.0, limit=(12, 16))
    g.hang(["apron1", "apron2"], stiff=(30, 20), hang=(24, 26), damp=6, drift=(0.05, 0.16), phase=3.0, rad=0.03, limit=(70, 40))
    claw = lambda o=0.0: {"@fing.L": (0, 0, -26 - o), "@thumb.L": (0, 12, -14)}
    B = g.pose(hip=(0.01, 0, -0.050), hrot=(20, 3, 0), chest=(8, 3, 0), head=(-26, 3, 0), rh=(0.30, 0.14, -0.33), rw=(0.05, 0.17, 1), ra=(0.2, 0.9, -0.3), re=(0.8, -0.5, -0.4),
               lh=(-0.34, 0.06, -0.41), lw=(0.25, 0.9, -0.25), la=(-0.05, 0.3, -1), le=(-0.8, -0.5, -0.2), rf=(0.17, -0.11, 0), lf=(-0.16, 0.18, 0), rfr=(-26, 0), lfr=(8, 0), two=0.0, gd=0.5)

    def idle(p):
        s, c = math.sin(2 * math.pi * p), math.cos(2 * math.pi * p)
        d = dict(B)
        d["hip"] = (0.01 + 0.006 * c, 0, -0.050 - 0.012 * (0.5 + 0.5 * s))
        d["chest"] = (8 + 1.0 * c, 3 - 2.4 * s, 0.6 * c)
        d["head"] = (-26 + 3.0 * c, 3 + 1.8 * s, 0)
        d["rh"] = (0.30, 0.14, -0.33 + 0.010 * math.sin(2 * math.pi * p - 0.8))
        d["lh"] = (-0.34, 0.06 + 0.008 * c, -0.41 + 0.014 * math.sin(2 * math.pi * p - 1.0))
        d["fk"] = claw(9 * math.sin(2 * math.pi * p + 0.6))
        return d

    g.func("idle", 2.4, idle)

    # ---- เดินลุย: ทวนชี้เฉียงหน้า แขนซ้ายแกว่ง ผ้าคลุมกางตามลม
    def walk(p, d):
        c = math.cos(2 * math.pi * p)
        d["rh"], d["rw"] = (0.33, 0.04 - 0.07 * c, -0.39), (-0.17, 0.90, 0.44 + 0.05 * math.sin(4 * math.pi * p))
        d["ra"], d["re"] = (-0.1, 0.2, -1), (0.7, -0.8, -0.1)
        d["lh"], d["le"] = (-0.31, 0.02 + 0.25 * c, -0.37 + 0.07 * max(0, c)), (-0.6, -0.8, -0.2)
        d["fk"] = claw(6)
        return d

    g.wind = (0, 1.9, 0.25)
    march(g, "move", 0.86, A.merge(B, chest=(2, 6, 0), head=(0, 2, 0)), stride=0.84, lift=0.13, duty=0.56, lean=13, bob=0.030, sway=0.022, twist=9, roll=2.5, width=0.12, over=walk, sink=0.10)

    # ---- attack1 แทง: ดึงทวนถอยหลังสองมือ -> พุ่งก้าวแทงมือเดียว ด้ามไหลในกำมือ
    P = g.pose
    coil = P(B, hip=(0.05, -0.17, -0.20), hrot=(-36, 12, 0), chest=(-30, 6, 5), head=(62, -12, -4), two=1, gd=0.50, slide=-0.30, RH=(0.30, -0.36, 1.05), RW=(-0.08, 1, 0.02), RA=(-0.3, 0.1, -1), LA=(0.6, 0.2, -0.6),
             re=(0.6, -0.9, 0.2), LH=(-0.05, 0.15, 1.05), rf=(0.21, -0.32, 0), rfr=(-58, 0), lf=(-0.14, 0.26, 0), lfr=(4, 0))
    lunge = P(B, hip=(0, 0.31, -0.18), hrot=(28, 15, 0), chest=(34, 9, -5), head=(-54, -18, 0), two=0, slide=0.34, RH=(0.06, 1.12, 1.10), RW=(-0.02, 1, -0.02), RA=(0.3, 0.2, -1), LH=(-0.50, 0.24, 1.02), LW=(0.2, 0.5, 0.85), LA=(-0.65, 0.35, -0.45),
              le=(-0.8, -0.5, -0.1), rf=(0.11, 0.55, 0), rfr=(-2, 0), lf=(-0.17, -0.26, 0), lfr=(34, 32))
    over = P(lunge, hip=(0, 0.35, -0.22), hrot=(34, 17, 0), chest=(42, 10, -8), head=(-64, -20, 0), slide=0.42, RH=(0.0, 1.17, 1.03), RW=(-0.05, 1, -0.05), LH=(-0.52, -0.12, 1.10), LW=(-0.1, -0.2, 1), LA=(-0.7, -0.6, -0.4))
    push = P(B, hip=(0.02, 0.10, -0.20), hrot=(-2, 14, 0), chest=(4, 8, 0), head=(2, -16, 0), two=0, slide=0.05, RH=(0.24, 0.46, 1.06), RW=(-0.05, 1, 0.0), RA=(0.0, 0.15, -1), LH=(-0.16, 0.52, 1.02), LW=(0.1, 0.9, 0.3), LA=(0.45, 0.3, -0.7),
             re=(0.7, -0.8, 0.1), rf=(0.16, 0.12, 0.05), rfr=(-28, 6), lf=(-0.155, 0.02, 0), lfr=(18, 8))
    rec = P(B, hip=(0.02, 0.13, -0.12), hrot=(14, 8, 0), chest=(12, 4, 0), head=(-24, -6, 0), slide=0.08, RH=(0.28, 0.46, 1.06), RW=(0.05, 0.62, 0.8), rf=(0.15, 0.20, 0.09), rfr=(-14, 12), lf=(-0.16, 0.0, 0), lfr=(14, 8))
    g.clip("attack1", [K(0, base=B), K(0.30, "io", base=A.merge(coil, hip=(0.03, -0.08, -0.12), hrot=(-16, 8, 0), chest=(-12, 4, 2), head=(26, -8, 0), slide=-0.1)), K(0.62, "out", base=coil),
                       K(0.80, "io", base=A.merge(coil, hip=(0.055, -0.19, -0.22), chest=(-34, 7, 6)), slide=-0.36), K(0.86, "in", base=push), K(0.92, "lin", base=lunge), K(1.03, "out", base=over), K(1.18, "io", base=A.merge(over, hip=(0, 0.33, -0.20), chest=(38, 9, -6))), K(1.40, "io", base=rec), K(1.62, "io", base=B)])

    # ---- attack2 กวาด: บิดตัวเก็บทวนไว้หลังขวา -> กวาดเต็มวงไปซ้าย
    c1 = P(B, hip=(0.05, -0.06, -0.18), hrot=(-34, 8, 4), chest=(-40, 6, 8), head=(66, -10, -6), two=1, gd=-0.42, RH=(0.42, -0.16, 1.05), RW=(0.62, -0.76, 0.16), re=(0.9, -0.4, 0.2), LH=(0.12, 0.12, 1.0), rf=(0.23, -0.20, 0), rfr=(-50, 0), lf=(-0.15, 0.22, 0), lfr=(2, 0))
    c2 = P(c1, hip=(0.06, -0.09, -0.22), hrot=(-40, 9, 5), chest=(-46, 6, 10), head=(74, -10, -8), RH=(0.38, -0.24, 1.04), RW=(0.42, -0.88, 0.20))
    s1 = P(B, hip=(0.02, 0.10, -0.24), hrot=(-4, 14, 0), chest=(-2, 10, 0), head=(4, -14, 0), two=1, gd=-0.42, slide=0.12, RH=(0.30, 0.44, 0.80), RW=(0.42, 0.90, -0.16), rf=(0.21, -0.06, 0.03), rfr=(-20, 20), lf=(-0.15, 0.24, 0), lfr=(6, 0))
    s2 = P(B, hip=(-0.03, 0.14, -0.23), hrot=(34, 10, -4), chest=(38, 8, -8), head=(-54, -10, 0), two=1, gd=-0.42, slide=0.16, RH=(-0.10, 0.52, 0.84), RW=(-0.74, 0.66, -0.12), rf=(0.17, 0.22, 0), rfr=(-6, 0), lf=(-0.15, 0.20, 0), lfr=(16, 0))
    s3 = P(B, hip=(-0.05, 0.12, -0.20), hrot=(46, 8, -6), chest=(50, 6, -12), head=(-70, -8, 4), two=1, gd=-0.42, slide=0.06, RH=(-0.30, 0.34, 1.00), RW=(-0.93, -0.30, 0.20), rf=(0.17, 0.24, 0), rfr=(-2, 0), lf=(-0.15, 0.18, 0), lfr=(30, 6))
    r2 = P(B, hip=(0, 0.05, -0.12), hrot=(26, 6, 0), chest=(20, 4, 0), head=(-38, -4, 0), two=0, RH=(0.20, 0.40, 1.10), RW=(-0.45, 0.45, 0.8), LH=(-0.34, 0.22, 0.98), rf=(0.17, 0.05, 0.07), rfr=(-14, 10), lf=(-0.155, 0.18, 0))
    g.clip("attack2", [K(0, base=B), K(0.40, "io", base=c1), K(0.66, "out", base=c2), K(0.82, "lin", base=A.merge(c2, hip=(0.06, -0.10, -0.23), chest=(-49, 6, 11))), K(0.90, "in", base=s1), K(0.96, "lin", base=s2), K(1.12, "out", base=s3), K(1.24, "io", base=A.merge(s3, chest=(46, 6, -10))), K(1.50, "io", base=r2), K(1.74, "io", base=B)])

    # ---- attack3 กระโดดปัก: ย่อลึก -> ทะยาน ทวนกลับหัวเหนือศีรษะ -> ปักลง
    d1 = P(B, hip=(0, -0.08, -0.40), hrot=(6, 36, 0), chest=(4, 16, 0), head=(-10, -44, 0), two=1, gd=-0.36, slide=-0.20, RH=(0.28, 0.24, 0.66), RW=(0.16, 0.95, 0.30), RA=(-0.2, 0.2, -1), LH=(-0.05, 0.1, 0.7), rf=(0.19, -0.08, 0), lf=(-0.17, 0.14, 0), rfr=(-24, 0), lfr=(12, 0))
    a1 = P(B, hip=(0, 0.04, 0.58), hrot=(0, -10, 0), chest=(0, -12, 0), head=(0, 26, 0), two=1, gd=-0.28, slide=-0.62, RH=(0.07, 0.24, 2.34), RW=(0.0, 0.50, -0.86), RA=(0, 1, 0.5), re=(0.9, 0.4, 0.1), le=(-0.9, 0.4, 0.1), LH=(0.0, 0.1, 2.5), rf=(0.14, -0.24, 0.54), rfr=(-6, 58), lf=(-0.15, 0.10, 0.76), lfr=(6, 34))
    lift = P(B, hip=(0, 0.02, 0.10), hrot=(2, 10, 0), chest=(2, 0, 0), head=(-4, -8, 0), two=1, gd=-0.32, slide=-0.40, RH=(0.24, 0.44, 1.52), RW=(0.10, 0.98, -0.20), RA=(-0.1, 0.5, -0.4), re=(0.9, -0.3, 0.1), le=(-0.9, -0.3, 0.1), LH=(-0.05, 0.3, 1.5), LA=(0.2, 0.5, -0.4), rf=(0.17, -0.18, 0.12), rfr=(-14, 48), lf=(-0.16, 0.06, 0.16), lfr=(9, 40))
    a2 = P(a1, hip=(0, 0.05, 0.68), hrot=(0, -14, 0), chest=(0, -16, 0), head=(0, 38, 0), slide=-0.72, RH=(0.06, 0.14, 2.42), RW=(0.0, 0.52, -0.85), rf=(0.14, -0.32, 0.60), rfr=(-6, 66), lf=(-0.15, 0.02, 0.86), lfr=(6, 44))
    dn = P(B, hip=(0, 0.16, -0.42), hrot=(0, 32, 0), chest=(0, 24, 0), head=(0, -34, 0), two=1, gd=-0.36, slide=-0.78, RH=(0.06, 0.54, 0.70), RW=(0.0, 0.26, -0.96), RA=(0, 1, 0.2), re=(0.9, -0.2, 0.3), le=(-0.9, -0.2, 0.3), LH=(0, 0.5, 1.0), rf=(0.21, -0.12, 0), rfr=(-26, 26), lf=(-0.19, 0.26, 0), lfr=(14, 0))
    d2 = P(dn, hip=(0, 0.17, -0.47), hrot=(0, 35, 0), chest=(0, 27, 0), head=(0, -30, 0), RH=(0.06, 0.55, 0.62), RW=(0.0, 0.26, -0.96))
    r3 = P(B, hip=(0, 0.08, -0.20), hrot=(8, 12, 0), chest=(4, 8, 0), head=(-12, -14, 0), two=0, slide=-0.40, RH=(0.27, 0.44, 0.98), RW=(0.30, 0.80, -0.45), LH=(-0.32, 0.26, 0.92), rf=(0.20, -0.12, 0), rfr=(-26, 4), lf=(-0.18, 0.22, 0))
    r4 = P(B, slide=-0.1, RH=(0.32, 0.28, 1.06), RW=(0.35, 0.80, 0.45))
    g.clip("attack3", [K(0, base=B), K(0.42, "io", base=d1), K(0.64, "lin", base=A.merge(d1, hip=(0, -0.09, -0.44))), K(0.74, "in", base=lift), K(0.88, "out", base=a1), K(1.04, "out", base=a2), K(1.17, "in3", base=dn), K(1.25, "out", base=d2), K(1.46, "io", base=dn), K(1.74, "io", base=r3), K(1.90, "io", base=r4), K(2.06, "io", base=B)])

    # ---- โดนตี / ตาย / ผุดจากเงา
    g.clip("hit", [K(0, base=B), K(0.07, "out", base=A.merge(B, hip=(-0.02, -0.09, -0.10), hrot=(2, -11, -4), chest=(-14, -15, 8), head=(-6, 16, -10), rh=(0.36, 0.05, -0.27), lh=(-0.44, 0.10, -0.24))), K(0.38, "io", base=B)])
    k1 = P(B, hip=(0, -0.10, -0.10), hrot=(6, -10, 4), chest=(-6, -18, 8), head=(-4, 26, -8), LH=(-0.52, 0.10, 1.15), RH=(0.44, 0.12, 1.12), RW=(0.25, 0.1, 1))
    k2 = P(B, hip=(0.02, 0.02, -0.47), hrot=(10, 12, 0), chest=(4, 18, 4), head=(-8, 26, 6), RH=(0.33, 0.36, 0.95), RW=(0.02, -0.04, 1), LH=(-0.34, 0.24, 0.52), rf=(0.17, 0.24, 0), rfr=(-14, 0), lf=(-0.15, -0.34, 0), lfr=(6, 62), lk=(-0.1, 1, -0.4))
    k3 = P(k2, hip=(0.02, 0.05, -0.50), chest=(8, 30, 6), head=(-6, 34, 10), RH=(0.33, 0.40, 0.90), RW=(-0.10, 0.06, 1))
    k4 = P(B, hip=(-0.06, 0.20, -0.80), hrot=(14, 80, -6), chest=(6, 4, -4), head=(18, -16, 12), RH=(0.42, 0.86, 0.10), RW=(-0.42, 0.90, 0.0), RA=(0, 0.3, -1), LH=(-0.48, 0.66, 0.08), LW=(0.2, 1, 0), rf=(0.19, -0.66, 0), rfr=(-10, 74), lf=(-0.17, -0.62, 0), lfr=(16, 70), rk=(0.2, 0.2, -1), lk=(-0.3, 0.2, -1))
    g.limp = lambda t: 1.0 if t < 0.85 else max(0.06, 1 - (t - 0.85) / 0.22)
    g.clip("death", [K(0, base=B), K(0.14, "out", base=k1), K(0.46, "in", base=k2), K(0.78, "io", base=k3), K(1.06, "in", base=k4), K(1.14, "out", base=A.merge(k4, hip=(-0.06, 0.20, -0.775))), K(1.24, "in", base=k4), K(1.50, "lin", base=k4)])
    sink = 1.45
    u0 = P(B, hip=(0, 0, -0.44), hrot=(10, 24, 0), chest=(4, 26, 0), head=(-4, 34, 0), RH=(0.32, 0.30, 0.86), RW=(0.05, 0.12, 1), LH=(-0.26, 0.34, 0.60), rf=(0.18, 0.16, 0), rfr=(-16, 0), lf=(-0.15, -0.26, 0), lfr=(6, 56))
    dip = lambda q, z: A.merge(q, hip=(q["hip"][0], q["hip"][1], q["hip"][2] - z), rf=(q["rf"][0], q["rf"][1], q["rf"][2] - z), lf=(q["lf"][0], q["lf"][1], q["lf"][2] - z))
    u1 = P(B, hip=(0, 0.02, 0.0), hrot=(16, -6, 0), chest=(8, -12, 0), head=(-24, -6, 0), RH=(0.38, 0.22, 1.30), RW=(0.08, 0.05, 1), LH=(-0.50, 0.12, 0.96), lf=(-0.16, 0.18, 0))
    g.floor = None
    g.clip("spawn", [K(0, base=A.merge(dip(u0, sink), slide=-0.9)), K(0.52, "out", base=A.merge(u0, slide=0.0)), K(0.62, "io", base=u0), K(0.88, "out", base=u1), K(0.98, "in", base=A.merge(B, hip=(0.01, 0, -0.085))), K(1.15, "io", base=B)])
    return B


def build(preview=None):
    M.reset()
    rig = M.Rig(grown(BONES, GROW))
    rig.build()
    m = build_mesh()
    ob = m.build(rig)
    ob.data.transform(Matrix.Scale(GROW, 4))
    g = Giant(rig, toe=0.36 * GROW, heel=0.12 * GROW)
    animate(g)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=3.1, radius=0.75, eye=2.65, walkSpeed=round(0.84 * g.scale / (0.56 * 26 / 30), 2), attacks=dict(
        attack1=dict(dur=1.63, hit=[0.91], shape="line", range=5.0, width=1.1),
        attack2=dict(dur=1.73, hit=[0.92], shape="arc", range=4.2, arc=200),
        attack3=dict(dur=2.07, hit=[1.17], shape="leap", range=6.0, radius=2.6, air=[0.66, 1.17]))))
    print(NAME, "tris", ob["tris"], "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


if __name__ == "__main__":
    build()
