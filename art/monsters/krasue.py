"""กระสือโคม (แรงค์ B) - ใบหน้าหญิงซีดเหมือนกระเบื้องในม่านผมดำที่ลอยเหมือนหมึกในน้ำ ใต้ปลอกคอมีแต่ริ้วแพรเรืองแดงกับดวงโคมที่เต้นแทนหัวใจ

ครึ่งแรกของไฟล์คือเครื่องมือร่วมของเกต B (kongkoi tigerman leafbride นำเข้าจากไฟล์นี้):
  blade    แผ่นเรียวโค้ง (ปอยผม ริ้วแพร ใบตองฉีก ขน ผ้าขาด)     near   น้ำหนักกระดูกจากระยะถึงแกนกระดูก
  decals   ลายแปะบนผิวก้อนปั้น (ลายเสือ รอยร้าว)               patch  แผ่นรูปทรงอิสระแปะบนใบหน้า (ตา ปาก)
  Puppet   Beast + แขน IK เทียบอก + โซ่สปริงจำลองแรงจริง (ผม ผ้า หาง ตามแรงเหวี่ยงเอง)
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

F = np.float32
v3, norm, K = S.v3, S.norm, A.K


# ================================================================ เครื่องมือปั้น
def lerpn(vals, t):
    """ไล่ค่าหลายจุด (ตัวเลขหรือเวกเตอร์) ที่ตำแหน่ง t (0..1)"""
    v = np.asarray(vals, F)
    if v.ndim == 1:
        return np.interp(t, np.linspace(0, 1, len(v)), v).astype(F)
    return np.stack([np.interp(t, np.linspace(0, 1, len(v)), v[:, i]) for i in range(v.shape[1])], -1).astype(F)


def near(ch, bones, names, soft=0.045):
    """น้ำหนักกระดูกจากระยะถึงแกนกระดูกในรายชื่อ (นุ่มตรงข้อต่อ)"""
    D = []
    for n in names:
        a, b = v3(bones[n][1]), v3(bones[n][2])
        ab = b - a
        t = np.clip(((ch.v - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
        D.append(np.linalg.norm(ch.v - a - t[:, None] * ab, axis=1))
    D = np.stack(D)
    W = np.exp(-(D - D.min(0)) / soft)
    ch.w = {n: w.astype(F) for n, w in zip(names, W)}
    return ch


def _compact(V, faces, slots, C):
    """รวมจุดซ้ำ (ปลายแหลม) แล้วทิ้งหน้าที่แบนเป็นเส้น"""
    key = np.round(V / 1e-5).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    out, fs = [], []
    for f, s in zip(faces, slots):
        g = []
        for i in f:
            j = int(inv[i])
            if not g or g[-1] != j:
                g.append(j)
        if len(g) > 1 and g[0] == g[-1]:
            g.pop()
        if len(set(g)) >= 3:
            out.append(tuple(g))
            fs.append(s)
    return V[idx], out, fs, C[idx]


def blade(pts, width, slot, side=(1, 0, 0), n=8, thick=0.010, taper=(0.55, 1.0, 0.75, 0.0), fold=0.0, twist=0.0, under=None, rib=None, ribw=0.09,
          tears=(), sweep=0.0, shade=None, bone=None, open_back=False, angle=40.0):
    """แผ่นเรียวโค้งตามเส้น pts หน้าตัดข้าวหลามตัด (ขอบคม มีเส้นขอบสวย ไม่มีหน้าซ้อน)
    side = ทิศด้านกว้าง (เวกเตอร์เดียว หรือรายการไล่ตามยาว)  twist = องศาบิดรวม  fold = องศาที่ปีกสองข้างลู่ลงจากสันกลาง
    tears = [(ตำแหน่ง 0..1, ข้าง -1/+1, ลึก 0..1)] รอยฉีกแบบใบตอง  sweep = รอยฉีกเฉียงไปทางปลาย
    under = สีด้านใต้  rib = สีเส้นกลาง (กว้าง ribw)  shade = (โคน..ปลาย) ไล่ความสว่าง  open_back = ไม่ต้องมีด้านหลัง (ของติดกำแพง)"""
    ts = set(np.linspace(0, 1, n).round(4).tolist())
    nick = []
    for t0, sd, dp in tears:
        d = 0.018
        for q in (t0 - d, t0, t0 + d * 0.7):
            if 0 < q < 1:
                ts.add(round(q, 4))
        nick.append((round(t0, 4), sd, dp))
    ts = np.array(sorted(ts), F)
    m = len(ts)
    P = S.catmull(pts, 64)
    u64 = np.linspace(0, 1, 64)
    T64 = norm(np.gradient(P, axis=0))
    at = lambda X: np.stack([np.interp(ts, u64, X[:, i]) for i in range(3)], -1)
    P, T = at(P), norm(at(T64))
    sd0 = np.asarray(side, F)
    sd0 = np.repeat(sd0[None], m, 0) if sd0.ndim == 1 else lerpn(sd0, ts)
    s = norm(sd0 - T * (sd0 * T).sum(-1, keepdims=True))
    N = np.cross(T, s)
    if twist:
        a = np.radians(twist) * ts[:, None]
        s, N = s * np.cos(a) + N * np.sin(a), N * np.cos(a) - s * np.sin(a)
    w = width * 0.5 * lerpn(taper, ts)
    wl, wr = w.copy(), w.copy()
    for t0, sd, dp in nick:
        i = int(np.argmin(np.abs(ts - t0)))
        (wl if sd < 0 else wr)[i] *= 1 - dp
    cf, sf = math.cos(math.radians(fold)), math.sin(math.radians(fold))
    h = thick * 0.5 * np.clip(w / max(float(w.max()), 1e-6) * 1.6, 0.0, 1)
    rows = []
    e1 = P - s * (wl * cf)[:, None] - N * (wl * sf)[:, None] + T * (wl * sweep)[:, None]
    e2 = P + s * (wr * cf)[:, None] - N * (wr * sf)[:, None] + T * (wr * sweep)[:, None]
    top, bot = P + N * h[:, None], P - N * h[:, None]
    under = slot if under is None else under
    if rib is None:
        rows = [e1, top, e2] + ([] if open_back else [bot])
        pat = [(0, 1, slot), (1, 2, slot)] + ([] if open_back else [(2, 3, under), (3, 0, under)])
    else:
        rw = np.minimum(w, width * 0.5 * ribw)[:, None]
        rows = [e1, top - s * rw, top + s * rw, e2] + ([] if open_back else [bot])
        pat = [(0, 1, slot), (1, 2, rib), (2, 3, slot)] + ([] if open_back else [(3, 4, under), (4, 0, under)])
    k = len(rows)
    V = np.stack(rows, 1)
    V[w < 1e-5] = P[w < 1e-5][:, None]
    V = V.reshape(-1, 3)
    C = np.ones((len(V), 3), F)
    if shade is not None:
        C *= np.repeat(lerpn(shade, ts), k)[:, None] if np.asarray(shade).ndim == 1 else np.repeat(lerpn(shade, ts), k, 0)
    faces, fs = [], []
    for r in range(m - 1):
        for a, b, sl in pat:
            faces.append((r * k + a, (r + 1) * k + a, (r + 1) * k + b, r * k + b))
            fs.append(sl)
    if not open_back:
        ring = list(range(k))
        faces += [tuple(ring), tuple((m - 1) * k + i for i in reversed(ring))]
        fs += [slot, slot]
    V, faces, fs, C = _compact(V, faces, fs, C)
    ch = S.Chunk(V, faces, slot, None, angle, color=C, fslot=fs)
    if bone:
        ch.w = {bone: np.ones(len(V), F)}
    return ch


def snap(sc, P, it=6):
    """ดึงจุดเข้าหาผิวของก้อนปั้น"""
    P = np.asarray(P, F)
    for _ in range(it):
        P = P - sc.grad(P) * sc.dist(P)[:, None]
    return P


def decals(sc, specs, n=7, lift=0.004, taper=(0.0, 1.0, 0.7, 0.0), mid=True):
    """ลายแปะผิวหลายเส้นพร้อมกัน (เร็ว): specs = [(จุดตามเส้น, กว้าง, ช่องสี[, taper])]
    เส้นถูกดึงลงแนบผิวก้อน sc แล้วลอยขึ้น lift ม.  ปล่อยน้ำหนักกระดูกว่างไว้ ให้ Model คิดเองตามผิว"""
    t = np.linspace(0, 1, n)
    k = 3 if mid else 2
    P = snap(sc, np.concatenate([S.catmull(q[0], n) for q in specs])).reshape(-1, n, 3)
    N = sc.grad(P.reshape(-1, 3)).reshape(-1, n, 3)
    T = norm(np.gradient(P, axis=1))
    s = norm(np.cross(N, T))
    w = np.stack([q[1] * 0.5 * lerpn(q[3] if len(q) > 3 else taper, t) for q in specs])[..., None]
    E = snap(sc, np.concatenate([P - s * w, P + s * w]).reshape(-1, 3), 3).reshape(2, -1, n, 3)
    V = np.stack([E[0], P, E[1]] if mid else [E[0], E[1]], 2).reshape(-1, 3)          # (เส้น, แถว, k, 3)
    Nn = sc.grad(V)
    V = V + Nn * lift
    faces, fs = [], []
    for i, q in enumerate(specs):
        o = i * n * k
        f_ = [(o + r * k + a, o + r * k + a + 1, o + (r + 1) * k + a + 1, o + (r + 1) * k + a) for r in range(n - 1) for a in range(k - 1)]
        f0 = f_[len(f_) // 2]
        if float(np.cross(V[f0[1]] - V[f0[0]], V[f0[2]] - V[f0[0]]) @ Nn[f0[0]]) < 0:
            f_ = [tuple(reversed(f)) for f in f_]
        faces += f_
        fs += [q[2]] * len(f_)
    V, faces, fs, C = _compact(V, faces, fs, np.ones((len(V), 3), F))
    return S.Chunk(V, faces, fs[0], None, 60, color=C, fslot=fs)


def patch(sc, outline, slot, lift=0.003, at=(0, 0, 0), depth=0.5, face=(0, -1, 0)):
    """แผ่นรูปทรงอิสระฉายลงบนผิวก้อน: outline = จุด (x, z) มองจากด้านหน้า  ใช้ทำตา คิ้ว ปาก"""
    o = np.asarray(outline, F)
    o = np.concatenate([o, o.mean(0, keepdims=True)])
    d = norm(v3(face))
    P = np.stack([o[:, 0], np.zeros(len(o), F), o[:, 1]], 1) + v3(at) + d * depth
    for _ in range(60):
        P = P - d * np.maximum(sc.dist(P), 0)[:, None] * 0.9
    P = P + d * lift
    c = len(o) - 1
    faces = [(i, (i + 1) % c, c) for i in range(c)]
    n = np.cross(P[1] - P[0], P[c] - P[0])
    if float(n @ d) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return S.Chunk(P, faces, slot, None, 80)


# ================================================================ หุ่นเชิด: Beast + แขน + โซ่สปริง
def _ortho(X):
    x = X[..., 0]
    x = x / np.linalg.norm(x, axis=-1, keepdims=True)
    y = X[..., 1] - x * (x * X[..., 1]).sum(-1, keepdims=True)
    y = y / np.linalg.norm(y, axis=-1, keepdims=True)
    return np.stack([x, y, np.cross(x, y)], -1)


def _alignv(a, b):
    """หมุนน้อยที่สุดจาก a ไป b (หลายคู่พร้อมกัน)"""
    v, c = np.cross(a, b), np.clip((a * b).sum(-1), -0.995, 1)
    z = np.zeros(len(a))
    Kx = np.stack([np.stack([z, -v[:, 2], v[:, 1]], -1), np.stack([v[:, 2], z, -v[:, 0]], -1), np.stack([-v[:, 1], v[:, 0], z], -1)], 1)
    return np.eye(3) + Kx + Kx @ Kx / (1 + c)[:, None, None]


class Puppet(A.Beast):
    """Beast + แขน IK + โซ่สปริง  (ช่องของ Beast ใช้ได้ทั้งหมด)

    arms    {"r": ("upperarm.R", "forearm.R", "hand.R"), "l": (...)}  ท่าพักต้องงอศอกเล็กน้อย
              rh/lh (ขวา,หน้า,บน) ของข้อมือจากกึ่งกลางไหล่ หมุนตามอก · rw/lw ทิศปลายนิ้ว · ra/la ทิศหลังมือ (None = ตามแขน) · re/le ทิศศอก
    springs [([กระดูกเรียงจากโคน], dict(k=แรงดึงกลับ, c=แรงหน่วง, q=แรงต้านอากาศตอนเร็ว, g=แรงโน้มถ่วง, air=รับลม, lim=องศาที่เบี่ยงได้))]
    hits    [(กระดูก, จุด a, จุด b, รัศมี)] แคปซูลในท่าพัก กันโซ่ทะลุตัว
    lag     {"ช่อง": วินาทีที่ตามหลังช่องอื่น} ให้ส่วนปลายตามทีหลัง
    fk      '@กระดูก' (yaw,pitch,roll) · 's:กระดูก' (ขยายเพิ่ม, 0, 0) · 't:กระดูก' เลื่อน (ขวา,หน้า,บน)"""

    def __init__(self, rig, spine, legs=None, neck=(), jaw=None, tail=(), arms=None, springs=(), hits=(), lag=None, back=None):
        super().__init__(rig, spine, legs, neck, jaw, tail)
        self.arms, self.springs, self.hits, self.lag = dict(arms or {}), list(springs), list(hits), dict(lag or {})
        self.armof, self.arminfo, self.clav, self.ainfo = {}, {}, {}, {}
        for k, (a, b, h) in self.arms.items():
            S_, E, W = rig.head(a), rig.head(b), rig.head(h)
            u0, l0 = A._n(E - S_), A._n(W - E)
            line = A._n(W - S_)
            pole = (E - S_) - line * float((E - S_) @ line)
            pole = A._n(pole) if np.linalg.norm(pole) > 1e-4 else np.array([0, 1.0, 0])
            hinge = np.cross(u0, l0)
            hinge = A._n(hinge) if np.linalg.norm(hinge) > 1e-4 else A._n(np.cross(u0, -pole))
            hd = A._n(rig.tail(h) - rig.head(h))
            bk = np.asarray((back or {}).get(k, (0, 0, 1.0)), float)
            self.arminfo[k] = (u0, l0, pole, hinge, A._frame(hd, bk))
            self.armof[a] = k
            p = self.parent[a]
            if p.startswith("shoulder"):
                self.clav[p] = k
            rest = rig.head(h) - self._mid0()
            self.base[k + "h"] = (-rest[0], -rest[1], rest[2])
            self.base[k + "e"] = (-pole[0], -pole[1], pole[2])
            self.base[k + "w"] = self.base[k + "a"] = None
        self.skip = {x for t in self.legs.values() for x in t[1:]} | {x for t in self.arms.values() for x in t[1:]}
        self.legof = {t[0]: k for k, t in self.legs.items()}
        self.home = None

    def _mid0(self):
        return np.mean([self.rig.head(t[0]) for t in self.arms.values()], 0)

    # ---- ท่า 1 เฟรม -> หมุน D และตำแหน่ง P ของทุกกระดูก (พิกัดโมเดล)
    def pose(self, c, fk):
        rg = self.rig
        c = {**self.base, **c}
        D, P = {}, {}
        R, T = A.ypr(*c["rrot"]), A._rfu(c["root"])
        ns, nn, nt = max(1, len(self.spine) - 1), max(1, len(self.neck) - 1), max(1, len(self.tail))
        ch, nk = np.asarray(c["chest"], float) / ns, np.asarray(c["neck"], float) / nn
        for n in self.order:
            if n in self.skip:
                continue
            p = self.parent[n]
            if p is None:
                D[n], P[n] = R, T + R @ rg.head(n)
                continue
            P[n] = P[p] + D[p] @ (rg.head(n) - rg.head(p))
            d = D[p]
            if "t:" + n in fk:
                P[n] = P[n] + d @ A._rfu(fk["t:" + n])
            if n in self.legof:
                self._leg(self.legof[n], c, D, P, R, T)
                continue
            if n in self.armof:
                self._arm(self.armof[n], c, D, P)
                continue
            if n in self.clav:
                k = self.clav[n]
                base = d @ (rg.head(self.arms[k][0]) - rg.head(n))
                q = A._n(base + (self._hand(k, c, D, P) - P[n] - base) * 0.20)
                D[n] = A._align(A._n(base), q) @ d
                continue
            if n == self.spine[0]:
                P[n] = P[n] + d @ A._rfu(c["body"])
                d = d @ A.ypr(*c["brot"])
            elif n in self.spine:
                d = d @ A.ypr(*ch)
            elif self.neck and n == self.neck[-1]:
                d = d @ A.ypr(*c["head"]) if len(self.neck) > 1 else d @ A.ypr(*c["neck"]) @ A.ypr(*c["head"])
            elif n in self.neck:
                d = d @ A.ypr(*nk)
            elif n == self.jaw:
                d = d @ A.ypr(0, c["jaw"][0], 0)
            elif n in self.tail:
                i, w = self.tail.index(n), c["wave"]
                a, g = 2 * math.pi * (w[2] - i * 0.16), 0.45 + 0.75 * i / nt
                d = d @ A.ypr(c["tail"][0] / nt + w[0] * g * math.sin(a), c["tail"][1] / nt + w[1] * g * math.sin(a + 1.1), 0)
            if "@" + n in fk:
                d = d @ A.ypr(*fk["@" + n])
            D[n] = d
        return D, P

    def _leg(self, k, c, D, P, R, T):
        rg, (a, b, f) = self.rig, self.legs[k]
        u0, l0, pole0, hg0 = self.info[k]
        v = c[k]
        Rf = R @ A.ypr(v[4] if len(v) > 4 else 0, v[3], 0)
        toe = T + R @ (rg.tail(f) + A._rfu(v[:3]))
        an = toe + Rf @ (rg.head(f) - rg.tail(f))
        pole = D[self.parent[a]] @ pole0
        if len(v) > 5:                                       # ช่องที่ 6 = กางเข่าออก (ลบ = หุบเข้า)
            pole = pole + D[self.parent[a]] @ np.array([math.copysign(1, rg.head(a)[0]) * v[5], 0, 0])
        _, _, u, l, hinge = self._ik(P[a], an, a, b, f, pole)
        D[a], D[b], D[f] = A._frame(u, hinge) @ A._frame(u0, hg0).T, A._frame(l, hinge) @ A._frame(l0, hg0).T, Rf
        P[b] = P[a] + D[a] @ (rg.head(b) - rg.head(a))
        P[f] = P[b] + D[b] @ (rg.head(f) - rg.head(b))

    def _hand(self, k, c, D, P):
        ch = self.spine[-1]
        return P[ch] + D[ch] @ (self._mid0() - self.rig.head(ch) + A._rfu(c[k + "h"]))

    def _arm(self, k, c, D, P):
        rg, (a, b, h) = self.rig, self.arms[k]
        u0, l0, _, hg0, F0 = self.arminfo[k]
        Dc = D[self.spine[-1]]
        _, _, u, l, hinge = self._ik(P[a], self._hand(k, c, D, P), a, b, h, Dc @ A._rfu(c[k + "e"]))
        D[a], D[b] = A._frame(u, hinge) @ A._frame(u0, hg0).T, A._frame(l, hinge) @ A._frame(l0, hg0).T
        w, bk = c.get(k + "w"), c.get(k + "a")
        if w is None:
            D[h] = D[b]
        else:
            back = Dc @ A._rfu(bk) if bk is not None else D[b] @ F0[:, 0]
            D[h] = A._frame(Dc @ A._rfu(w), back) @ F0.T
        P[b] = P[a] + D[a] @ (rg.head(b) - rg.head(a))
        P[h] = P[b] + D[b] @ (rg.head(h) - rg.head(b))

    # ---- สปริง
    def _sim(self, seq, loop, wind, floor, start, phys=(1.0, 0.0), sub=4):
        if not self.springs:
            return
        rg, C = self.rig, [s[0] for s in self.springs]
        nc, L = len(C), max(len(c) for c in C)
        prm = [{**dict(k=60.0, c=5.0, q=0.6, g=0.0, air=1.0, lim=80.0), **s[1]} for s in self.springs]
        pk, pc, pq, pg, pa = (np.array([p[x] for p in prm])[:, None] for x in ("k", "c", "q", "g", "air"))
        pk, pg = pk * phys[0], pg + phys[1]
        lim = np.radians([p["lim"] for p in prm]) if phys[0] >= 1 else np.full(nc, 2.3)
        use = np.array([[i < len(c) for c in C] for i in range(L)])
        name = lambda i, j: C[j][min(i, len(C[j]) - 1)]
        vec = np.stack([[rg.tail(name(i, j)) - rg.head(name(i, j)) for j in range(nc)] for i in range(L)])
        off = np.stack([[rg.head(name(i, j)) - (rg.head(self.parent[name(i, j)]) if i < len(C[j]) else rg.head(name(i, j))) for j in range(nc)] for i in range(L)])
        ln = np.linalg.norm(vec, axis=-1)
        par = [self.parent[c[0]] for c in C]
        DP = np.stack([[D[p] for p in par] for D, P in seq])
        PP = np.stack([[P[p] for p in par] for D, P in seq])
        G = np.stack([[[D[self.parent[name(i, j)]].T @ D[name(i, j)] for j in range(nc)] for i in range(L)] for D, P in seq])
        tr = np.stack([[D[p].T @ (P[c[0]] - P[p]) for p, c in zip(par, C)] for D, P in seq])          # จุดเกาะ (รวมที่เลื่อนด้วย t:)
        hit = []
        for b, a0, a1, r in self.hits:
            q0, q1 = np.asarray(a0, float) - rg.head(b), np.asarray(a1, float) - rg.head(b)
            hit.append((np.stack([P[b] + D[b] @ q0 for D, P in seq]), np.stack([P[b] + D[b] @ q1 for D, P in seq]), r))
        N, h = len(seq), 1.0 / A.FPS / sub
        wind = np.asarray(wind, float)

        def goal0(f):
            X, Dp, head = np.zeros((L, nc, 3)), DP[f], PP[f] + (DP[f] @ tr[f][..., None])[..., 0]
            for i in range(L):
                Dp = Dp @ G[f, i]
                X[i] = head + (Dp @ vec[i][..., None])[..., 0]
                head = X[i]
            return X

        if loop:
            path = list(range(N - 1)) * 5 + [0]
            x, v = goal0(0), np.zeros((L, nc, 3))
            rec = len(path) - N
        else:
            path = [0] * (1 if start == "idle" and self.home else 20) + list(range(N))
            rec = len(path) - N
            x, v = (self.home[0].copy(), self.home[1].copy()) if start == "idle" and self.home else (goal0(0), np.zeros((L, nc, 3)))
        out = np.zeros((N, L, nc, 3, 3))
        prev = path[0]
        for step, f in enumerate(path):
            for s in range(1, sub + 1):
                a = s / sub
                Dp = _ortho(DP[prev] * (1 - a) + DP[f] * a)
                head = PP[prev] * (1 - a) + PP[f] * a + (Dp @ (tr[prev] * (1 - a) + tr[f] * a)[..., None])[..., 0]
                hp = [(q0[prev] * (1 - a) + q0[f] * a, q1[prev] * (1 - a) + q1[f] * a, r) for q0, q1, r in hit]
                for i in range(L):
                    if i:
                        head = head + (Dp @ (off[i] - vec[i - 1])[..., None])[..., 0]
                    Gd = Dp @ _ortho(G[prev, i] * (1 - a) + G[f, i] * a)
                    d0 = (Gd @ vec[i][..., None])[..., 0]
                    rv = v[i] - wind * pa
                    acc = pk * (head + d0 - x[i]) - (pc + pq * np.linalg.norm(rv, axis=1, keepdims=True)) * rv
                    acc[:, 2] -= pg[:, 0]
                    xn = x[i] + (v[i] + acc * h) * h
                    for A0, A1, r in hp:
                        ab = A1 - A0
                        q = np.clip(((xn - A0) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)[:, None]
                        w_ = xn - A0 - q * ab
                        dd = np.linalg.norm(w_, axis=1, keepdims=True)
                        xn = np.where(dd < r, xn + w_ / np.maximum(dd, 1e-6) * (r - dd), xn)
                    if floor is not None:
                        xn[:, 2] = np.maximum(xn[:, 2], floor)
                    r_ = xn - head
                    r_ = r_ / np.maximum(np.linalg.norm(r_, axis=1, keepdims=True), 1e-9)
                    dn = d0 / ln[i][:, None]
                    ca = (r_ * dn).sum(1)
                    perp = norm(r_ - dn * ca[:, None])
                    over = ca < np.cos(lim)
                    r_ = np.where(over[:, None], dn * np.cos(lim)[:, None] + perp * np.sin(lim)[:, None], r_)
                    xn = head + r_ * ln[i][:, None]
                    v[i] = (xn - x[i]) / h
                    x[i] = xn
                    Dp = _alignv(dn, r_) @ Gd
                    head = xn
                    if s == sub and step >= rec:
                        out[step - rec, i] = Dp
            prev = f
        if loop:
            out[N - 1] = out[0]
        if loop and start == "home":
            self.home = (x.copy(), v.copy())
        for f, (D, P) in enumerate(seq):
            for j, c in enumerate(C):
                for i, n in enumerate(c):
                    p = self.parent[n]
                    if i:
                        P[n] = P[p] + D[p] @ (rg.head(n) - rg.head(p))
                    D[n] = out[f, i, j]
        inch = {n for c in C for n in c}
        for n in self.order:                                 # ลูกของโซ่ (พู่ ลูกปัด) ตามไปด้วย
            if n not in inch and self._under(n, inch):
                p = self.parent[n]
                for f, (D, P) in enumerate(seq):
                    P[n] = P[p] + D[p] @ (rg.head(n) - rg.head(p))
                    D[n] = D[p]

    def _under(self, n, names):
        p = self.parent[n]
        while p:
            if p in names:
                return True
            p = self.parent[p]
        return False

    # ---- คลิป
    def clip(self, name, keys, loop=False, over=None, lag=None, wind=(0, 0, 0), floor=0.02, start=None, settle=0.28, phys=(1.0, 0.0)):
        """คีย์เฟรมเหมือน Beast.clip   settle = วินาทีท้ายคลิปที่โซ่ค่อย ๆ กลับไปตรงกับ idle (0 = ปล่อยไว้)   start='pose' = เริ่มโซ่จากท่าของคลิปเอง
        phys = (ตัวคูณแรงดึงกลับ, แรงโน้มถ่วงที่เพิ่ม) เช่นตอนตายให้ผมกับผ้าหมดแรงร่วงลงพื้น"""
        ks, cur, cfk = [], dict(self.base), {}
        for t, e, d, fk in keys:
            cur, cfk = {**cur, **d}, {**cfk, **fk}
            ks.append((t, e, cur, cfk))
        if loop:
            ks[-1] = (ks[-1][0], ks[-1][1], ks[0][2], ks[0][3])
        T = ks[-1][0]
        nf = max(1, round(T * A.FPS))
        lag = {**self.lag, **(lag or {})}
        fr = []
        for f in range(nf + 1):
            t = T * f / nf
            c, fk = self._sample(ks, t)
            for dl in set(lag.values()):
                late = self._sample(ks, max(0.0, t - dl * min(1.0, (T - t) / 0.2)))
                for ch, q in lag.items():
                    if q == dl and ch in c:
                        c[ch] = late[0][ch]
                    elif q == dl and ch in fk:
                        fk[ch] = late[1].get(ch, fk[ch])
            if over:
                c = dict(over(f / nf, dict(c)))
                fk = {**fk, **c.pop("fk", {})}
            fr.append((c, fk))
        return self.bake(name, fr, loop, wind, floor, start or "idle", 0 if loop else settle, phys)

    def func(self, name, dur, fn, loop=True, wind=(0, 0, 0), floor=0.02, start=None, settle=0.28):
        nf = max(1, round(dur * A.FPS))
        fr = []
        for f in range(nf + 1):
            q = dict(fn(0.0 if loop and f == nf else f / nf))
            fk = q.pop("fk", {})
            fr.append(({**self.base, **q}, fk))
        return self.bake(name, fr, loop, wind, floor, start or ("home" if name == "idle" else "idle"), 0 if loop else settle)

    def bake(self, name, frames, loop=False, wind=(0, 0, 0), floor=0.02, start="idle", settle=0.0, phys=(1.0, 0.0)):
        rg = self.rig
        seq = [self.pose(c, fk) for c, fk in frames]
        self._sim(seq, loop, wind, floor, start, phys)
        quats, locs, N = {n: [] for n in self.order}, {}, len(seq)
        for D, P in seq:
            for n in self.order:
                p, R0 = self.parent[n], rg.rest[n]
                q = Matrix(R0.T @ (D[p].T if p else np.eye(3)) @ D[n] @ R0).to_quaternion()
                if quats[n] and quats[n][-1].dot(q) < 0:
                    q.negate()
                quats[n].append(q)
        chain = [n for s in self.springs for n in s[0]]
        if start == "home":
            self.homeq = {n: quats[n][0].copy() for n in chain}
        elif settle and self.home:
            for f in range(N):
                w = 1 - (N - 1 - f) / (settle * A.FPS)
                if w > 0:
                    w = w * w * (3 - 2 * w)
                    for n in chain:
                        quats[n][f] = quats[n][f].slerp(self.homeq[n], w)
        for n in self.order:
            p, R0 = self.parent[n], rg.rest[n]
            if n in chain:
                continue
            rel = rg.head(n) - (rg.head(p) if p else 0)
            ls = [R0.T @ ((D[p].T @ (P[n] - P[p]) if p else P[n]) - rel) for D, P in seq]
            if np.abs(ls).max() > 1e-4:
                locs[n] = ls
        scl = {}
        for n in self.order:
            s = [1 + float(np.atleast_1d(fk.get("s:" + n, 0.0))[0]) for _, fk in frames]
            if max(abs(x - 1) for x in s) > 1e-4:
                scl[n] = s
        act = A.write_action(rg.obj, name, quats, locs, scl)
        self.actions.append(act)
        return act


def chain(name, pts, parent, side=""):
    """กระดูกต่อเนื่องตามจุด pts -> dict เพิ่มเข้า BONES   ชื่อ = name1.L name2.L ..."""
    o = {}
    for i in range(len(pts) - 1):
        o[f"{name}{i + 1}{side}"] = (parent if i == 0 else f"{name}{i}{side}", tuple(map(float, pts[i])), tuple(map(float, pts[i + 1])))
    return o


def flip(pts):
    return [(-p[0],) + tuple(p[1:]) for p in pts]


# ================================================================ กระสือโคม
NAME = "krasue"
PAL = {0: "#4b4050", 1: "#1e1826", 2: "#c4adb4", 3: "#7c2138", 4: "#efe6da", 5: "#6b1f35", 6: "#d8c6bd", 7: "#8e2239",
       20: "#a86f3e", 21: "#33202f", 24: "#ff4a62", 25: "#a31d36", 26: "#ff9a86"}
Z = 1.58                                                    # กลางใบหน้า

HAIR = {"hf": [(0.105, -0.055, Z + 0.06), (0.158, -0.110, Z - 0.16), (0.215, -0.115, Z - 0.41), (0.195, -0.165, Z - 0.63)],
        "hs": [(0.135, 0.030, Z + 0.05), (0.280, 0.045, Z - 0.13), (0.440, 0.010, Z - 0.33), (0.610, -0.070, Z - 0.42)],
        "hb": [(0.085, 0.115, Z + 0.03), (0.240, 0.280, Z - 0.17), (0.365, 0.430, Z - 0.41), (0.500, 0.620, Z - 0.56)]}
BACK = [(0, 0.135, Z + 0.04), (0, 0.310, Z - 0.17), (0, 0.460, Z - 0.44), (0, 0.690, Z - 0.66)]
TIPS = {"hf": (0.150, -0.250, Z - 0.73), "hs": (0.745, -0.170, Z - 0.35), "hb": (0.590, 0.790, Z - 0.53), "hc": (0.0, 0.900, Z - 0.70)}
RIB = {"ra": [(0.030, -0.025, Z - 0.29), (0.085, -0.055, Z - 0.60), (0.060, 0.020, Z - 0.90), (0.120, 0.050, Z - 1.20)],
       "rb": [(0.045, 0.030, Z - 0.29), (0.160, 0.120, Z - 0.52), (0.210, 0.270, Z - 0.78), (0.330, 0.390, Z - 0.98)]}
TAILR = [(0, 0.045, Z - 0.29), (0.02, 0.130, Z - 0.60), (-0.03, 0.210, Z - 0.93), (0.03, 0.390, Z - 1.22)]

BONES = {
    "root": (None, (0, 0, 0), (0, 0.12, 0)),
    "body": ("root", (0, 0.01, Z - 0.27), (0, 0.01, Z - 0.15)),
    "head": ("body", (0, 0.01, Z - 0.13), (0, 0.01, Z + 0.15)),
    "jaw": ("head", (0, -0.015, Z - 0.060), (0, -0.110, Z - 0.115)),
    "heart": ("body", (0, -0.005, Z - 0.30), (0, -0.005, Z - 0.56)),
}
for nm, pts in HAIR.items():
    BONES.update(chain(nm, pts, "head", ".L"))
    BONES.update(chain(nm, flip(pts), "head", ".R"))
BONES.update(chain("hc", BACK, "head"))
for nm, pts in RIB.items():
    BONES.update(chain(nm, pts, "body", ".L"))
    BONES.update(chain(nm, flip(pts), "body", ".R"))
BONES.update(chain("rc", TAILR, "body"))


def names(p, side="", n=3):
    return [f"{p}{i + 1}{side}" for i in range(n)]


def face_mass(slot):
    f = S.Sculpt(slot, voxel=0.0080, adapt=0.2)
    f.add(S.ell((0, 0.022, Z + 0.048), (0.110, 0.126, 0.116)), 0.03, "head")
    f.add(S.ell((0, -0.030, Z - 0.004), (0.095, 0.098, 0.124)), 0.05, "head")
    f.add(S.cone((0, -0.050, Z - 0.070), (0, -0.086, Z - 0.122), 0.057, 0.027), 0.05, "head")
    f.add(S.cone((0, -0.122, Z + 0.020), (0, -0.137, Z - 0.026), 0.0075, 0.0105), 0.016, "head")
    return f


def jaw_weights(ch, mouth):
    """ขากรรไกรอ้าได้โดยผิวหน้าไม่ขาด: ใต้ปากตามขากรรไกร แก้มยืดตาม"""
    x, y, z = np.abs(ch.v[:, 0]), ch.v[:, 1], ch.v[:, 2]
    st = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))
    b = 0.0015 + 0.045 * st((x - 0.028) / 0.045)
    w = st((mouth + b * 0.4 - z) / b) * st((0.035 - y) / 0.07)
    ch.w = {"head": (1 - w).astype(F), "jaw": w.astype(F)}


def closest(P, chains):
    """โซ่ที่ปอยนี้ควรเกาะ: ตัวที่ผ่านใกล้ช่วงกลางถึงปลายที่สุด (ปอยหนึ่งเกาะโซ่เดียว จะได้ไม่ยืดเป็นแผ่น)"""
    P = np.asarray(P, float)
    f = lambda c: sum(np.linalg.norm(np.asarray(BONES[c[i]][2]) - P, axis=1).min() for i in (1, 2))
    return min(chains, key=f)


def rooted(ch):
    """โคนผมติดหนังศีรษะ ไม่เลื่อนตามโซ่"""
    q = np.clip((ch.v[:, 2] - (Z - 0.005)) / 0.095, 0, 1)
    q = q * q * (3 - 2 * q)
    for n in ch.w:
        ch.w[n] = ch.w[n] * (1 - q)
    ch.w["head"] = ch.w.get("head", 0) + q
    return ch


def lantern(c, prof, n, rib, slots, frame):
    """โคมกลีบ: ซี่โคมแคบสลับช่องแสงกว้าง  prof = [(รัศมี, z)] จากล่างขึ้นบน"""
    th = np.radians(np.concatenate([[360 / n * k - rib, 360 / n * k + rib] for k in range(n)]))
    k = len(th)
    V = []
    for r, z in prof:
        V += [(r * math.cos(t), r * math.sin(t), z) for t in th]
    faces, fs = [], []
    for l in range(len(prof) - 1):
        for i in range(k):
            j = (i + 1) % k
            faces.append((l * k + i, l * k + j, (l + 1) * k + j, (l + 1) * k + i))
            fs.append(frame if i % 2 == 0 else slots[l])
    V, faces, fs, _ = _compact(np.asarray(V, F) + v3(c), faces, fs, np.ones((len(V), 3), F))
    return S.Chunk(V, faces, slots[0], None, 50, fslot=fs)


GUIDES = [(-60, [(0.010, -0.098, Z + 0.140), (0.098, -0.092, Z + 0.085)] + HAIR["hf"][1:] + [TIPS["hf"]]),
          (2, [(0.012, -0.010, Z + 0.165), (0.132, 0.020, Z + 0.085)] + HAIR["hs"][1:] + [TIPS["hs"]]),
          (52, [(0.012, 0.060, Z + 0.160), (0.098, 0.128, Z + 0.075)] + HAIR["hb"][1:] + [TIPS["hb"]]),
          (90, [(0.0, 0.085, Z + 0.155), (0.0, 0.160, Z + 0.070)] + BACK[1:] + [TIPS["hc"]])]


def guide(phi):
    """เส้นนำของม่านผมที่มุม phi (-60 = ข้างแก้ม, 0 = ข้างหู, 90 = ท้ายทอย)"""
    for (a, A0), (b, B0) in zip(GUIDES, GUIDES[1:]):
        if phi <= b:
            t = (phi - a) / (b - a)
            return np.asarray(A0, float) * (1 - t) + np.asarray(B0, float) * t
    return np.asarray(GUIDES[-1][1], float)


def across(P):
    """ทิศด้านกว้างของปอยผม: ขนานผิวม่าน (ด้านบนหันออกนอกเสมอ)"""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    out = []
    for p, t in zip(P, T):
        r = p - np.array([0, 0.03, Z + 0.03])
        if p[2] < Z - 0.05:
            r = np.array([p[0], p[1] - 0.03, 0.16])
        out.append(np.cross(r, t))
    return norm(np.asarray(out, F))


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.45)
    # ---- ใบหน้ากระเบื้อง: ปากเป็นรอยกรีดที่อ้าได้ ข้างในมีแสงโคม
    mouth = Z - 0.066
    face = face_mass(2)
    m.sculpt(face_mass(2).cut(S.ell((0, -0.110, mouth), (0.034, 0.060, 0.0036)), 0.003), tris=820, field=False)
    ch = m.chunks[-1]
    jaw_weights(ch, mouth)
    mid = np.asarray([ch.v[list(f)].mean(0) for f in ch.f], F)
    ch.fslot = [1 if d < -0.0045 and q[1] < -0.02 and abs(q[2] - mouth) < 0.02 else 2 for d, q in zip(face.dist(mid), mid)]      # ผนังในปากมืด
    ch.n = norm(ch.n * 0.22 + norm(ch.v - v3((0, 0.02, Z - 0.01))) * 0.78)      # ผิวหน้าเรียบแบบการ์ตูน: เงาตัดเส้นเดียวไม่เลอะ
    m.field.append(face)
    m.sculpt(S.Sculpt(2, voxel=0.011, adapt=0.4).add(S.cone((0, 0.020, Z - 0.07), (0, 0.008, Z - 0.26), 0.047, 0.040), 0.02, "head"), tris=80, field=False, shade=0.80)
    # ตาหลุบเศร้า: เปลือกตาหนาเข้ม เหลือเสี้ยวเรืองแดงใต้เปลือก, คิ้วโศก, ปากแดงเข้ม
    ex, ez = 0.043, Z + 0.004
    eye = [(-0.031, -0.003), (-0.022, 0.011), (-0.004, 0.018), (0.018, 0.014), (0.046, 0.001), (0.030, -0.008), (0.008, -0.013), (-0.016, -0.011)]
    m.add(patch(face, [(ex + x, ez + z) for x, z in eye], 1, 0.0035), bone="head", mir=True)
    iris = [(-0.020, -0.0035), (-0.006, 0.0015), (0.012, 0.0010), (0.031, -0.0015), (0.018, -0.0065), (0.004, -0.0095), (-0.011, -0.0085)]
    m.add(patch(face, [(ex + x, ez + z) for x, z in iris], 24, 0.0065), bone="head", mir=True)
    brow = [(-0.028, 0.036), (-0.004, 0.041), (0.022, 0.037), (0.048, 0.024), (0.022, 0.0425), (-0.006, 0.0475), (-0.028, 0.0425)]
    m.add(patch(face, [(ex + x, ez + z) for x, z in brow], 1, 0.003), bone="head", mir=True)
    m.add(patch(face, [(-0.027, mouth + 0.0010), (-0.010, mouth + 0.0095), (0, mouth + 0.0065), (0.010, mouth + 0.0095), (0.027, mouth + 0.0010)], 3, 0.0035), bone="head")
    m.add(patch(face, [(-0.022, mouth - 0.0010), (0.022, mouth - 0.0010), (0.010, mouth - 0.0130), (-0.010, mouth - 0.0130)], 3, 0.0035), bone="jaw")
    m.sculpt(S.Sculpt(5, voxel=0.010).add(S.ell((0, -0.046, mouth - 0.004), (0.046, 0.046, 0.026)), 0.01, "head"), tris=60, field=False, shade=0.6)
    for x, l in ((0.007, 0.010), (0.019, 0.022)):
        m.add(S.lathe([(0.0, -l), (0.0046, 0.004)], 4, 4, (x, -0.100 + x * x * 14, mouth + 0.004)), bone="head", mir=True)
    # ---- กะโหลกผม + ม่านผม
    cap = S.Sculpt(0, voxel=0.0125, adapt=0.3)
    cap.add(S.ell((0, 0.034, Z + 0.060), (0.130, 0.140, 0.127)), 0.02, "head")
    cap.add(S.ell((0, 0.090, Z - 0.050), (0.108, 0.088, 0.130)), 0.06, "head")
    cap.cut(S.ell((0, -0.150, Z - 0.025), (0.092, 0.140, 0.140)), 0.015)
    m.sculpt(cap, tris=260, field=False, shade=0.72)
    rnd = np.random.default_rng(11)
    for sx in (1, -1):
        sd_ = ".L" if sx > 0 else ".R"
        chains = [names("hf", sd_), names("hs", sd_), names("hb", sd_), names("hc")]
        for phi, ln, w, n in ((-58, 1.0, 0.115, 8), (-36, 0.86, 0.130, 7), (-12, 1.0, 0.150, 8), (10, 0.80, 0.140, 7), (30, 0.98, 0.165, 8), (52, 0.88, 0.160, 7), (73, 1.0, 0.165, 8), (88, 0.82, 0.130, 7)):
            P = S.catmull(guide(phi + (6 if sx < 0 else 0)), 40)
            sd = across(P)
            q = np.linspace(0, 1, 40)[:, None]
            P = P + sd * (0.050 * q ** 1.2 * np.sin(q * 7.5 + rnd.uniform(0, 6)))
            k = int(39 * min(1.0, ln * (1 + 0.10 * rnd.uniform(-1, 0.6)))) + 1
            P, sd = P[:k], sd[:k]
            if sx < 0:
                P, sd = P * v3((-1, 1, 1)), sd * v3((1, -1, -1))
            i = np.linspace(0, k - 1, n).astype(int)
            m.add(rooted(near(blade(P[i], w, 0, sd[i], n, 0.036, (0.50, 0.95, 1.0, 0.95, 0.72, 0.42, 0), fold=16, under=5, shade=(0.66, 0.88, 1.0, 0.76, 0.62, 0.52, 0.42)), BONES, closest(P, chains), 0.05)))
    # มวยผมหลวม ๆ กับพวงดอกมะลิและปิ่นยาว: จุดเด่นเวลามองจากด้านบน
    bc = v3((0.0, 0.105, Z + 0.205))
    bun = S.Sculpt(0, voxel=0.0125, adapt=0.3)
    bun.add(S.ell(bc, (0.074, 0.078, 0.056)), 0.02, "head")
    bun.add(S.torus(bc + v3((0.012, 0.0, 0.020)), 0.044, 0.026, (18, 14, 0)), 0.012, "head")
    m.sculpt(bun, tris=220, field=False, shade=0.92)
    for i in range(13):                                                     # พวงดอกมะลิรัดมวย
        a = 2 * math.pi * i / 13
        m.add(S.lathe([(0.0, -0.0215), (0.0150, 0.002), (0.0, 0.0215)], 6, 5, tuple(bc + v3((0.081 * math.cos(a), 0.085 * math.sin(a), -0.026))), axis=(-math.sin(a), math.cos(a), 0.12)), bone="head")
    for x, l in ((0.050, 0.20), (0.078, 0.13)):                             # อุบะมะลิห้อยลงบนม่านผม
        P = S.catmull([bc + v3((x, 0.060, -0.030)), bc + v3((x + 0.030, 0.125, -0.10)), bc + v3((x + 0.055, 0.170, -0.10 - l))], 6)
        for j in range(1, 6):
            m.add(near(S.lathe([(0.0, -0.022), (0.0105 if j < 5 else 0.014, -0.004), (0.0, 0.016)], 6, 5, tuple(P[j]), axis=tuple(P[j - 1] - P[j])), BONES, ["head", "hb1.L", "hb2.L"], 0.05))
    m.add(S.pipe([(0.165, 0.060, Z + 0.262), (-0.135, 0.160, Z + 0.196)], (0.0065, 0.0030), 20, 5), bone="head")
    m.add(S.lathe([(0.0, -0.012), (0.018, 0.0), (0.006, 0.016), (0.012, 0.026), (0.0, 0.044)], 20, 6, (0.165, 0.060, Z + 0.262), axis=(0.93, -0.31, 0.20)), bone="head")
    # ---- ปลอกคอกลีบโลหะ: จุดที่คอกลายเป็นแพร
    cz = Z - 0.245
    m.add(S.lathe([(0.0, -0.036), (0.040, -0.034), (0.074, -0.018), (0.070, -0.004), (0.052, 0.010), (0.050, 0.026), (0.040, 0.032)], 20, 12, (0, 0.006, cz), fslots=[21, 21, 20, 21, 20, 20]), bone="body")
    for i in range(9):
        a = math.radians(-90 + 40 * i)
        d = np.array([math.cos(a), math.sin(a), 0])
        c = np.array([0, 0.006, cz - 0.012])
        m.add(blade([c + d * 0.056, c + d * 0.094 + (0, 0, -0.016), c + d * 0.108 + (0, 0, -0.064)], 0.048, 20, np.cross((0, 0, 1), d), 4, 0.010, (0.55, 1.0, 0.75, 0), under=21, bone="body"))
    # ---- ดวงโคมหัวใจ
    hz, hc = Z - 0.455, (0, -0.012, Z - 0.455)
    m.add(lantern(hc, [(0.022, -0.100), (0.060, -0.066), (0.088, -0.018), (0.090, 0.022), (0.066, 0.068), (0.030, 0.096)], 7, 8.5, [25, 24, 26, 24, 25], 21), bone="heart")
    m.add(S.lathe([(0.036, 0.090), (0.042, 0.100), (0.012, 0.112), (0.010, 0.190)], 20, 8, hc), bone="heart")
    m.add(S.lathe([(0.0, -0.140), (0.018, -0.130), (0.014, -0.116), (0.038, -0.104), (0.032, -0.092)], 20, 8, hc), bone="heart")
    m.add(blade([(0, -0.012, hz - 0.130), (0.008, -0.016, hz - 0.20), (-0.006, -0.006, hz - 0.30)], 0.040, 7, (1, 0, 0), 4, 0.026, (0.4, 1, 0.8, 0.1), bone="heart"))
    # ---- ริ้วแพร: ผ้าไหมแดงเข้ม ขอบในเรืองแสง ปลายจางหาย
    silk = [("ra", 1, 1.0, 0.105, 150, 0.0), ("ra", -1, 0.88, 0.095, -170, 1.7), ("rb", 1, 0.94, 0.115, 190, 0.6), ("rb", -1, 1.0, 0.110, -150, 2.4), ("rc", 1, 1.0, 0.140, 130, 3.0), ("ra", 1, 0.72, 0.030, 0, 4.0), ("ra", -1, 0.80, 0.030, 0, 5.0), ("rb", 1, 0.76, 0.034, 0, 2.0)]
    for i, (nm, sx, ln, w, tw, ph) in enumerate(silk):
        G = np.asarray(TAILR if nm == "rc" else RIB[nm], float)
        G = np.concatenate([G, [G[-1] + (G[-1] - G[-2]) * 0.45 + (0.02, 0.07, 0.06)]])
        P = S.catmull(G, 40)[: int(39 * ln) + 1]
        q = np.linspace(0, 1, len(P))[:, None]
        P = P + v3((1, 0.4, 0)) * (0.045 * q ** 0.8 * np.sin(q * 8 + ph))
        if sx < 0:
            P = P * v3((-1, 1, 1))
        al = names("rc") if nm == "rc" else names("ra", ".L" if sx > 0 else ".R") + names("rb", ".L" if sx > 0 else ".R")
        if w > 0.05:
            c = blade(P[np.linspace(0, len(P) - 1, 11).astype(int)], w, 7, (1, -0.4, 0.1), 11, 0.010, (0.30, 0.8, 1.0, 0.92, 1.0, 0.65, 0), twist=tw, under=25, rib=24, ribw=0.20, shade=(1, 1, 0.92, 0.78, 0.55, 0.28))
        else:
            c = blade(P[np.linspace(0, len(P) - 1, 7).astype(int)], w, 24, (1, -0.4, 0.1), 7, 0.012, (0.6, 1.0, 1.0, 0.8, 0), shade=(1, 0.9, 0.7, 0.4))
        m.add(near(c, BONES, al, 0.05))
    ob = m.build(rig)
    return rig, ob


CH = {"hf": 0.9, "hs": 0.35, "hb": 0.6, "hc": 0.1, "ra": 0.55, "rb": 0.8, "rc": 0.2}        # เฟสคลื่นของแต่ละโซ่


def wave(p, hair=7.0, silk=9.0, flare=0.0, lift=0.0, n=1):
    """คลื่นใต้น้ำของผมกับแพร  flare = กางม่านผมออก  lift = ยกแพรมาข้างหน้า"""
    o = {}
    for nm, ph in CH.items():
        for sd in ([""] if nm in ("hc", "rc") else [".L", ".R"]):
            sx = 0 if not sd else (1 if sd == ".L" else -1)
            am = hair if nm[0] == "h" else silk
            for i in range(3):
                a = 2 * math.pi * (n * p - i * 0.17 + ph + (0.23 if sx < 0 else 0))
                g = 0.45 + 0.45 * i
                pit, rol = am * g * math.sin(a), am * 0.8 * g * math.cos(a * 1.0 + ph * 5)
                if nm[0] == "h":
                    q = flare * (1.0 if i == 0 else 0.35)
                    pit += q * {"hf": -0.55, "hs": -0.05, "hb": 0.70, "hc": 0.95}[nm]
                    rol += q * sx * {"hf": 0.75, "hs": 1.05, "hb": 0.70, "hc": 0}[nm]
                else:
                    pit -= lift * (0.6 if i else 1.0) * {"ra": 1.0, "rb": 0.9, "rc": 1.1}[nm]
                    rol += lift * 0.25 * sx
                o[f"@{nm}{i + 1}{sd}"] = (0, pit, rol)
    return o


def beat(p, n=2):
    """จังหวะหัวใจ ตุบ-ตุบ"""
    q = (p * n) % 1
    return 0.16 * math.exp(-((q - 0.10) / 0.05) ** 2) + 0.10 * math.exp(-((q - 0.30) / 0.06) ** 2)


def animate(rig):
    hairs = [names(n, s) for n in ("hf", "hs", "hb") for s in (".L", ".R")] + [names("hc")]
    silks = [names(n, s) for n in ("ra", "rb") for s in (".L", ".R")] + [names("rc")]
    r = Puppet(rig, ["body"], neck=["head"], jaw="jaw", lag={"head": 0.02},
               springs=[(c, dict(k=62, c=5.6, q=0.9, g=0.5, lim=68)) for c in hairs] + [(c, dict(k=38, c=4.0, q=0.7, g=1.0, lim=80)) for c in silks],
               hits=[("body", (0, 0.0, Z - 0.30), (0, 0.0, Z - 0.52), 0.10)])
    B = dict(brot=(0, 5, 0), head=(0, 4, 7))
    s1 = lambda q: math.sin(2 * math.pi * q)

    def idle(p):
        return dict(body=(0.018 * s1(p + 0.25), 0.012 * s1(p), 0.050 * s1(p)), brot=(3 * s1(p + 0.1), 5 + 2.0 * s1(p + 0.3), 2.0 * s1(p + 0.25)), head=(4 * s1(p + 0.55), 4 + 2.5 * s1(p + 0.6), 7 + 2.5 * s1(p + 0.4)),
                    fk={**wave(p), "s:heart": (beat(p), 0, 0)})

    def move(p):
        return dict(body=(0.05 * s1(p), 0.02 * s1(2 * p), -0.02 + 0.055 * s1(2 * p + 0.1)), brot=(5 * s1(p + 0.1), 30 + 4 * s1(2 * p), 7 * s1(p + 0.05)), head=(-5 * s1(p), -22 - 3 * s1(2 * p + 0.2), -5 * s1(p + 0.1)), jaw=(5,),
                    fk={**wave(p, 8, 11), "s:heart": (beat(p, 2), 0, 0)})

    r.func("idle", 2.4, idle)
    r.func("move", 1.1, move, wind=(0, 2.0, 0.2))
    # พุ่งกัด: ถอยขดตัว ผมชี้ไปข้างหน้า -> พุ่งวาบเดียว งับ -> สะบัดหน้า แล้วลอยกลับ
    over = lambda base: (lambda p, c: {**c, "fk": {**wave(p, 4, 6, base["flare"](p), base["lift"](p)), "s:heart": (base["heart"](p), 0, 0)}})
    kd = A.keyed
    T1 = 1.10
    r.clip("attack1", [
        K(0, base=B),
        K(0.26, "out", body=(0.06, -0.30, 0.13), brot=(14, -20, 8), head=(-10, 30, -12), jaw=(6,)),
        K(0.44, "io", body=(0.08, -0.38, 0.16), brot=(18, -26, 10), head=(-14, 32, -16), jaw=(20,)),
        K(0.54, "in", body=(0, 0.52, -0.16), brot=(-4, 40, 0), head=(4, -62, 4), jaw=(56,)),
        K(0.60, "out", body=(-0.03, 0.60, -0.15), brot=(-10, 36, -4), head=(8, -34, 10), jaw=(2,)),
        K(0.72, "io", body=(-0.05, 0.50, -0.08), brot=(-14, 22, -8), head=(20, -16, 18), jaw=(3,)),
        K(T1, "io", body=(0, 0, 0), jaw=(0,), **B),
    ], over=over(dict(flare=kd((0, 0), (0.24, 26, "out"), (0.40, 34), (0.52, 0, "out"), (1, 0)), lift=kd((0, 0), (0.24, 34, "out"), (0.40, 42), (0.50, -8, "in"), (1, 0)), heart=kd((0, 0), (0.40, 0.30, "out"), (0.52, 0.0, "in"), (1, 0)))))
    # ดวงไฟแดงสามดวง: ลอยสูง กางม่านผมเป็นรัศมี หัวใจพอง -> กระชากไปข้างหน้า ปล่อยไฟ
    r.clip("attack2", [
        K(0, base=B),
        K(0.36, "out", body=(0, -0.12, 0.24), brot=(-10, -14, -4), head=(6, -14, 12), jaw=(4,)),
        K(0.58, "io", body=(0, -0.16, 0.28), brot=(-14, -18, -6), head=(8, -18, 14), jaw=(12,)),
        K(0.68, "in", body=(0, 0.24, 0.02), brot=(4, 26, 2), head=(0, -8, 0), jaw=(34,)),
        K(0.80, "out", body=(0, 0.28, -0.02), brot=(6, 28, 2), head=(0, -6, -2), jaw=(26,)),
        K(1.25, "io", body=(0, 0, 0), jaw=(0,), **B),
    ], over=over(dict(flare=kd((0, 0), (0.30, 44, "out"), (0.46, 56), (0.55, -10, "in"), (0.7, 0), (1, 0)), lift=kd((0, 0), (0.30, 46, "out"), (0.46, 58), (0.55, 20, "in"), (1, 0)), heart=kd((0, 0), (0.30, 0.45, "out"), (0.47, 0.75), (0.54, 1.05, "in"), (0.62, -0.25, "out"), (1, 0)))))
    r.clip("hit", [K(0, base=B), K(0.08, "out", body=(0.05, -0.20, 0.05), brot=(-24, -26, 16), head=(-16, -20, 20), jaw=(22,)), K(0.17, "io", body=(0.04, -0.18, 0.02), brot=(-16, -14, 8), jaw=(10,)), K(0.38, "io", body=(0, 0, 0), jaw=(0,), **B)], settle=0.18)
    # ตาย: หัวใจหรี่ -> หมดแรงลอย ร่วงลง ผมกับแพรแผ่เป็นแอ่งหมึก
    r.clip("death", [
        K(0, base=B),
        K(0.16, "out", body=(0, -0.10, 0.14), brot=(10, -20, -8), head=(-8, -26, -10), jaw=(26,), fk={"s:heart": (0.5, 0, 0)}),
        K(0.34, "io", body=(0, -0.10, 0.08), brot=(20, -8, 6), head=(6, 12, 8), jaw=(10,), fk={"s:heart": (-0.55, 0, 0)}),
        K(0.70, "in", body=(0.04, -0.04, -1.16), brot=(36, -44, 28), head=(4, 8, 12), jaw=(4,), fk={"s:heart": (-0.8, 0, 0)}),
        K(0.80, "out", body=(0.04, -0.04, -1.12), brot=(38, -50, 33)),
        K(1.00, "io", body=(0.04, -0.04, -1.18), brot=(41, -56, 36), head=(6, 6, 16), jaw=(0,)),
        K(1.40, "io"),
    ], settle=0, floor=0.035, phys=(0.40, 7.0))
    r.clip("spawn", [
        K(0, body=(0, 0, -1.95), brot=(150, 20, 0), head=(0, 40, 0), fk={"s:heart": (0.6, 0, 0)}),
        K(0.50, "out", body=(0, 0, 0.14), brot=(24, -8, 0), head=(0, 18, 0), fk={"s:heart": (0.5, 0, 0)}),
        K(0.68, "io", body=(0, 0, 0.10), brot=(6, -4, 0), head=(0, -8, 0), jaw=(12,), fk={"s:heart": (0.1, 0, 0)}),
        K(1.0, "io", body=(0, 0, 0), jaw=(0,), **B, fk={"s:heart": (0, 0, 0)}),
    ], start="pose", floor=None)
    return r


if __name__ == "__main__":
    rig, ob = build()
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=1.7, radius=0.34, eye=1.58, walkSpeed=2.7, hover=1.5, attacks=dict(
        attack1=dict(dur=1.10, hit=[0.56], shape="leap", range=3.2, radius=0.8),
        attack2=dict(dur=1.27, hit=[0.68], shape="projectile", speed=8.5, count=3, spread=26, range=13))))
    print(NAME, "tris", ob["tris"], "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)
