"""ชุดเครื่องมือปั้นโมเดลด้วยสคริปต์ Blender (รันใน Blender 5.x)

แนวคิด
  * Sculpt  = ดินน้ำมันดิจิทัล: บวกรูปทรงง่าย ๆ (ทรงรี แคปซูล กล่อง ท่อ) เข้าด้วยกันแบบกลืนรอยต่อ
              แล้วแปลงเป็นเมชด้วย OpenVDB  ได้ผิวโค้งต่อเนื่อง และรู้น้ำหนักกระดูกจากระยะห่างอัตโนมัติ
  * Loft/Slab/Strand/Box = งานพื้นผิวแข็งหรือผ้า ที่ต้องการขอบคม
  * ทุกหน้าโพลีกอนชี้ไปที่ "ช่องสี" 1 ใน 32 ช่องของพาเลต (ผ่าน UV) เกมจึงเปลี่ยนสีชุด/ผิว/ผมได้ทันที
              ช่อง 0-23 = สีปกติ, ช่อง 24-31 = เรืองแสง

แกน: Z ขึ้น, ตัวละครหันหน้าไปทาง -Y, ซ้ายของตัวละครคือ +X  (ส่งออก glTF แล้วหันหน้า +Z)
หน่วย: เมตร
"""
import math
import numpy as np

F = np.float32
SLOTS = 32
GLOW0 = 24


# ---------------------------------------------------------------- เวกเตอร์เล็ก ๆ
def v3(a):
    return np.asarray(a, dtype=F)


def norm(a):
    a = np.asarray(a, dtype=F)
    n = np.linalg.norm(a, axis=-1, keepdims=True)
    return a / np.maximum(n, 1e-9)


def rot_xyz(deg):
    """เมทริกซ์หมุน 3x3 จากองศา (x, y, z) หมุน X ก่อน แล้ว Y แล้ว Z"""
    x, y, z = [math.radians(d) for d in deg]
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], F)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], F)
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], F)
    return rz @ ry @ rx


def basis_from_dir(d, up=(0, 0, 1)):
    """เมทริกซ์ที่แกน Z ชี้ไปทาง d (คอลัมน์ = แกน x, y, z)"""
    z = norm(d)
    u = v3(up)
    if abs(float(z @ norm(u))) > 0.98:
        u = v3((0, 1, 0)) if abs(z[1]) < 0.9 else v3((1, 0, 0))
    x = norm(np.cross(u, z))
    y = np.cross(z, x)
    return np.stack([x, y, z], axis=1).astype(F)


def catmull(pts, n):
    """เส้นโค้งผ่านทุกจุด (Catmull-Rom) สุ่มมา n จุด  pts: (k, d)"""
    p = np.asarray(pts, dtype=F)
    k = len(p)
    if k == 1:
        return np.repeat(p, n, 0)
    if k == 2:
        t = np.linspace(0, 1, n, dtype=F)[:, None]
        return p[0] * (1 - t) + p[1] * t
    e = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for u in np.linspace(0, k - 1, n):
        i = min(int(u), k - 2)
        t = float(u - i)
        a, b, c, d = e[i], e[i + 1], e[i + 2], e[i + 3]
        out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.asarray(out, dtype=F)


# ---------------------------------------------------------------- รูปทรง SDF
class Prim:
    """รูปทรงหนึ่งชิ้น: fn(P)->ระยะห่าง  พร้อมกล่องขอบเขต lo..hi"""
    __slots__ = ("fn", "lo", "hi", "mir")

    def __init__(self, fn, lo, hi, mir=None):
        self.fn, self.lo, self.hi, self.mir = fn, v3(lo), v3(hi), mir


def _mirror_prim(p):
    s = np.array([-1, 1, 1], F)
    lo, hi = p.lo * s, p.hi * s
    return Prim(lambda P, f=p.fn: f(P * s), np.minimum(lo, hi), np.maximum(lo, hi))


def _bounds(c, ext, R):
    e = np.abs(R) @ v3(ext) if R is not None else v3(ext)
    return v3(c) - e, v3(c) + e


def ball(c, r):
    c = v3(c)
    return Prim(lambda P: np.linalg.norm(P - c, axis=-1) - r, c - r, c + r)


def ell(c, r, rot=None):
    """ทรงรี  r = (rx, ry, rz)"""
    c, r = v3(c), v3(r)
    R = rot_xyz(rot) if rot is not None else None

    def fn(P):
        q = P - c
        if R is not None:
            q = q @ R
        k0 = np.linalg.norm(q / r, axis=-1)
        k1 = np.linalg.norm(q / (r * r), axis=-1)
        return np.where(k1 < 1e-6, -float(r.min()), k0 * (k0 - 1) / np.maximum(k1, 1e-6))

    return Prim(fn, *_bounds(c, r, R))


def cone(a, b, ra, rb):
    """แคปซูลหัวท้ายรัศมีต่างกัน (แขน ขา หาง)"""
    a, b = v3(a), v3(b)
    ba = b - a
    L2 = float(ba @ ba) + 1e-12
    rr = ra - rb
    a2 = L2 - rr * rr
    il2 = 1.0 / L2

    def fn(P):
        pa = P - a
        y = pa @ ba
        z = y - L2
        x2 = ((pa * L2 - ba * y[..., None]) ** 2).sum(-1)
        y2 = y * y * L2
        z2 = z * z * L2
        k = np.sign(rr) * rr * rr * x2
        c1 = np.sign(z) * a2 * z2 > k
        c2 = np.sign(y) * a2 * y2 < k
        d = (np.sqrt(np.maximum(x2 * max(a2, 1e-9) * il2, 0)) + y * rr) * il2 - ra
        d = np.where(c2, np.sqrt(np.maximum(x2 + y2, 0)) * il2 - ra, d)
        d = np.where(c1, np.sqrt(np.maximum(x2 + z2, 0)) * il2 - rb, d)
        return d

    m = max(ra, rb)
    return Prim(fn, np.minimum(a, b) - m, np.maximum(a, b) + m)


def box(c, half, r=0.0, rot=None):
    c, h = v3(c), v3(half)
    R = rot_xyz(rot) if rot is not None else None
    h2 = np.maximum(h - r, 1e-4)

    def fn(P):
        q = P - c
        if R is not None:
            q = q @ R
        q = np.abs(q) - h2
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r

    return Prim(fn, *_bounds(c, h, R))


def cyl(a, b, r, rnd=0.0):
    """ทรงกระบอกหัวตัด จาก a ถึง b"""
    a, b = v3(a), v3(b)
    L = float(np.linalg.norm(b - a))
    d = (b - a) / max(L, 1e-9)
    c = (a + b) / 2
    hh = L / 2 - rnd

    def fn(P):
        q = P - c
        y = q @ d
        x = np.sqrt(np.maximum((q * q).sum(-1) - y * y, 0)) - (r - rnd)
        y = np.abs(y) - hh
        return np.minimum(np.maximum(x, y), 0) + np.sqrt(np.maximum(x, 0) ** 2 + np.maximum(y, 0) ** 2) - rnd

    return Prim(fn, np.minimum(a, b) - r, np.maximum(a, b) + r)


def torus(c, R_, r, rot=None):
    c = v3(c)
    R = rot_xyz(rot) if rot is not None else None

    def fn(P):
        q = P - c
        if R is not None:
            q = q @ R
        x = np.sqrt(q[..., 0] ** 2 + q[..., 1] ** 2) - R_
        return np.sqrt(x * x + q[..., 2] ** 2) - r

    return Prim(fn, *_bounds(c, (R_ + r, R_ + r, r), R))


def halfspace(point, normal, ext=5.0):
    """ครึ่งปริภูมิ (ใช้ตัด): ด้านที่ normal ชี้ไปคือด้านนอก"""
    p, n = v3(point), norm(normal)
    return Prim(lambda P: (P - p) @ n, p - ext, p + ext)


# ---------------------------------------------------------------- ผลรวมแบบกลืน
def smin(a, b, k):
    if k <= 1e-6:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


class Chunk:
    """ชิ้นเมชย่อย 1 ชิ้น ก่อนรวมร่าง"""

    def __init__(self, verts, faces, slot, normals=None, angle=40.0, color=None, weights=None, fslot=None):
        self.v = np.asarray(verts, dtype=F).reshape(-1, 3)
        self.f = faces                       # list ของ tuple/ndarray
        self.slot = slot
        self.fslot = fslot                   # ช่องสีต่อหน้า (ถ้ามี)
        self.n = normals                     # normal ต่อจุด (ผิวโค้ง) หรือ None = คิดตามมุมขอบ
        self.angle = angle
        self.c = np.ones((len(self.v), 3), F) if color is None else np.asarray(color, dtype=F)
        self.w = weights                     # dict bone -> (N,)

    def xform(self, R=None, t=None, s=None):
        if s is not None:
            self.v = self.v * v3(s)
        if R is not None:
            self.v = self.v @ np.asarray(R, F).T
            if self.n is not None:
                self.n = self.n @ np.asarray(R, F).T
        if t is not None:
            self.v = self.v + v3(t)
        return self

    def mirrored(self):
        s = np.array([-1, 1, 1], F)
        w = None
        if self.w:
            w = {swap_side(b): a.copy() for b, a in self.w.items()}
        return Chunk(self.v * s, [tuple(reversed(tuple(f))) for f in self.f], self.slot,
                     None if self.n is None else self.n * s, self.angle, self.c.copy(), w, self.fslot)


def swap_side(name):
    if name is None:
        return None
    if name.endswith(".L"):
        return name[:-2] + ".R"
    if name.endswith(".R"):
        return name[:-2] + ".L"
    return name


class Sculpt:
    """ก้อนดินน้ำมัน 1 ก้อน = 1 สี"""

    def __init__(self, slot=0, voxel=0.012, adapt=0.25, wsoft=0.022):
        self.slot, self.voxel, self.adapt, self.wsoft = slot, voxel, adapt, wsoft
        self.items = []    # (prim, k, op, bone)

    def add(self, prim, k=0.03, bone=None, mir=False):
        self.items.append((prim, k, "+", bone))
        if mir:
            self.items.append((_mirror_prim(prim), k, "+", swap_side(bone)))
        return self

    def cut(self, prim, k=0.01, mir=False):
        self.items.append((prim, k, "-", None))
        if mir:
            self.items.append((_mirror_prim(prim), k, "-", None))
        return self

    def keep(self, prim, k=0.01):
        """เก็บเฉพาะส่วนที่อยู่ในรูปทรงนี้"""
        self.items.append((prim, k, "&", None))
        return self

    def tube(self, pts, radii, bones=None, k=0.02, n=None, mir=False, flat=None):
        """ท่อโค้ง (หาง เขา หนวด)  bones = ชื่อเดียว หรือรายการไล่ตามความยาว"""
        pts = np.asarray(pts, F)
        rad = np.asarray(radii, F).reshape(-1, 1)
        n = n or max(4, len(pts) * 3)
        P = catmull(pts, n)
        t = np.linspace(0, len(rad) - 1, n)
        R = np.interp(t, np.arange(len(rad)), rad[:, 0])
        for i in range(n - 1):
            if bones is None or isinstance(bones, str):
                b = bones
            else:
                b = bones[min(int((i + 0.5) / (n - 1) * len(bones)), len(bones) - 1)]
            self.add(cone(P[i], P[i + 1], float(R[i]), float(R[i + 1])), k, b, mir)
        return self

    # -- ประเมินค่าที่จุดใด ๆ
    def dist(self, P):
        P = np.asarray(P, F)
        d = None
        for prim, k, op, _ in self.items:
            e = prim.fn(P)
            if d is None:
                d = e if op != "-" else -e
            elif op == "+":
                d = smin(d, e, k)
            elif op == "-":
                d = smax(d, -e, k)
            else:
                d = smax(d, e, k)
        return d

    def grad(self, P, h=None):
        h = h or self.voxel * 0.35
        P = np.asarray(P, F)
        g = np.zeros_like(P)
        for i in range(3):
            o = np.zeros(3, F)
            o[i] = h
            g[:, i] = self.dist(P + o) - self.dist(P - o)
        return norm(g)

    def weights(self, P):
        out = {}
        P = np.asarray(P, F)
        ds, bs = [], []
        for prim, k, op, bone in self.items:
            if op == "+" and bone:
                ds.append(prim.fn(P))
                bs.append(bone)
        if not ds:
            return None
        D = np.stack(ds)
        D = D - D.min(0)
        W = np.exp(-D / self.wsoft)
        for b, w in zip(bs, W):
            out[b] = np.maximum(out[b], w) if b in out else w
        return out

    def mesh(self, slot=None):
        """แปลงเป็น Chunk"""
        import openvdb
        lo = np.min([p.lo for p, _, op, _ in self.items if op == "+"], 0)
        hi = np.max([p.hi for p, _, op, _ in self.items if op == "+"], 0)
        vx = self.voxel
        pad = 3 * vx + max(k for _, k, _, _ in self.items) * 0.3
        lo, hi = lo - pad, hi + pad
        n = np.ceil((hi - lo) / vx).astype(int) + 1
        ax = [lo[i] + np.arange(n[i], dtype=F) * vx for i in range(3)]
        far = F(1.0)
        G = np.full(tuple(n), far, F)
        first = True
        for prim, k, op, _ in self.items:
            m = max(k, 3 * vx) + vx
            if op == "+":
                i0 = np.maximum(np.floor((prim.lo - m - lo) / vx).astype(int), 0)
                i1 = np.minimum(np.ceil((prim.hi + m - lo) / vx).astype(int) + 1, n)
            else:
                i0, i1 = np.zeros(3, int), n
            if (i1 <= i0).any():
                continue
            sl = tuple(slice(a, b) for a, b in zip(i0, i1))
            X, Y, Z = np.meshgrid(ax[0][sl[0]], ax[1][sl[1]], ax[2][sl[2]], indexing="ij")
            e = prim.fn(np.stack([X, Y, Z], -1)).astype(F)
            if op == "+":
                G[sl] = smin(G[sl], e, k)
            elif op == "-":
                G[sl] = smax(G[sl], -e, k)
            else:
                G[sl] = smax(G[sl], e, k)
        band = 3 * vx
        G = np.clip(G, -band, band)
        g = openvdb.FloatGrid(float(band))
        g.copyFromArray(G)
        pts, tris, quads = g.convertToPolygons(isovalue=0.0, adaptivity=float(self.adapt))
        P = pts.astype(F) * vx + lo
        for _ in range(2):                     # ดึงจุดให้แนบผิวจริง
            N = self.grad(P)
            P = P - N * np.clip(self.dist(P), -vx, vx)[:, None]
        N = self.grad(P)
        faces = [tuple(int(i) for i in t) for t in tris] + [tuple(int(i) for i in q) for q in quads]
        # ตรวจทิศหน้าโพลีกอนให้หันออก
        if faces:
            s = 0.0
            for f in faces[:: max(1, len(faces) // 200)]:
                a, b, c = P[f[0]], P[f[1]], P[f[2]]
                s += float(np.cross(b - a, c - a) @ N[f[0]])
            if s < 0:
                faces = [tuple(reversed(f)) for f in faces]
        return Chunk(P, faces, self.slot if slot is None else slot, N, weights=self.weights(P))


# ---------------------------------------------------------------- ผิวแข็ง / ผ้า / ผม
def loft(rings, slot, seg=16, arc=(0, 360), cap=(True, True), thick=0.0, angle=40.0, bones=None, power=2.0):
    """ผิวที่ลากผ่านวงแหวนซ้อนกัน (เสื้อคลุม กระโปรง แขนเสื้อ รองเท้าบูต)

    rings: รายการ dict(c=ศูนย์กลาง, r=(rx, ry), rot=องศา xyz หรือ dir=ทิศแกน, bone=ชื่อ, wob=ฟังก์ชัน(มุมเรเดียน)->ตัวคูณรัศมี)
    arc: ช่วงมุมองศา (0 = +X, 90 = +Y หลัง, 270 = -Y หน้า) ไม่ครบวงได้ เช่นผ้าคลุมหลัง
    """
    a0, a1 = math.radians(arc[0]), math.radians(arc[1])
    closed = abs((a1 - a0) - 2 * math.pi) < 1e-4
    m = seg if closed else seg + 1
    th = a0 + (a1 - a0) * np.arange(m) / seg
    V, W = [], {}
    nR = len(rings)
    for ri, g in enumerate(rings):
        rx, ry = g["r"] if hasattr(g["r"], "__len__") else (g["r"], g["r"])
        ct, st = np.cos(th), np.sin(th)
        pw = g.get("pow", power)
        if pw != 2.0:
            q = (np.abs(ct) ** pw + np.abs(st) ** pw) ** (-1.0 / pw)
        else:
            q = np.ones_like(ct)
        w = np.array([g["wob"](t) for t in th]) if "wob" in g else np.ones(m)
        loc = np.stack([rx * ct * q * w, ry * st * q * w, np.zeros(m)], -1)
        if "zwob" in g:
            loc[:, 2] += np.array([g["zwob"](t) for t in th])
        if "dir" in g:
            R = basis_from_dir(g["dir"], g.get("up", (0, -1, 0)))
        else:
            R = rot_xyz(g.get("rot", (0, 0, 0)))
        V.append(loc @ R.T + v3(g["c"]))
        b = g.get("bone")
        if b:
            for name, ww in (b.items() if isinstance(b, dict) else [(b, 1.0)]):
                W.setdefault(name, np.zeros(nR * m, F))[ri * m:(ri + 1) * m] = ww
    V = np.concatenate(V)
    faces = []
    for r in range(nR - 1):
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            faces.append((r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i))
    if thick > 0:
        # เพิ่มความหนาเข้าด้านใน
        N = _vnormals(V, faces)
        nV = len(V)
        V = np.concatenate([V, V - N * thick])
        back = [tuple(reversed([i + nV for i in f])) for f in faces]
        edge = []
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            edge.append((j, i, i + nV, j + nV))
            a = (nR - 1) * m
            edge.append((a + i, a + j, a + j + nV, a + i + nV))
        if not closed:
            for r in range(nR - 1):
                a, b = r * m, (r + 1) * m
                edge.append((a, b, b + nV, a + nV))
                a, b = r * m + m - 1, (r + 1) * m + m - 1
                edge.append((b, a, a + nV, b + nV))
        faces = faces + back + edge
        W = {k: np.concatenate([w, w]) for k, w in W.items()}
    elif closed:
        if cap[0]:
            faces.append(tuple(range(m - 1, -1, -1)))
        if cap[1]:
            faces.append(tuple((nR - 1) * m + i for i in range(m)))
    ch = Chunk(V, faces, slot, None, angle, weights=W or None)
    return _orient(ch) if thick <= 0 and closed else ch


def _vnormals(V, faces):
    N = np.zeros_like(V)
    for f in faces:
        a, b, c = V[f[0]], V[f[1]], V[f[2]]
        n = np.cross(b - a, c - a)
        if len(f) > 3:
            n = n + np.cross(c - a, V[f[3]] - a)
        for i in f:
            N[i] += n
    return norm(N)


def _orient(ch):
    """กลับหน้าให้หันออกจากจุดศูนย์กลาง (ใช้กับรูปปิด)"""
    vol = 0.0
    c = ch.v.mean(0)
    for f in ch.f:
        a = ch.v[f[0]] - c
        for i in range(1, len(f) - 1):
            vol += float(np.dot(a, np.cross(ch.v[f[i]] - c, ch.v[f[i + 1]] - c)))
    if vol < 0:
        ch.f = [tuple(reversed(tuple(f))) for f in ch.f]
    return ch


def strand(pts, width, thick, slot, side=(1, 0, 0), n=7, bone="head", taper=(0.55, 1.0, 0.75, 0.0), bones=None, ridge=0.35, angle=50.0):
    """ปอยผมแบบอนิเมะ: ใบมีดโค้งปลายแหลม มีสันกลาง"""
    P = catmull(pts, n)
    T = np.gradient(P, axis=0)
    T = norm(T)
    tp = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper)
    V = []
    s0 = v3(side)
    for i in range(n):
        s = norm(s0 - T[i] * float(s0 @ T[i]))
        u = np.cross(T[i], s)
        w, h = width * tp[i] * 0.5, thick * (0.35 + 0.65 * tp[i]) * 0.5
        if tp[i] < 1e-3:
            V += [P[i]] * 6
            continue
        V += [P[i] - s * w, P[i] - s * w * ridge + u * h, P[i] + s * w * ridge + u * h,
              P[i] + s * w, P[i] + s * w * ridge - u * h, P[i] - s * w * ridge - u * h]
    V = np.asarray(V, F)
    faces = []
    for r in range(n - 1):
        for i in range(6):
            j = (i + 1) % 6
            q = (r * 6 + i, r * 6 + j, (r + 1) * 6 + j, (r + 1) * 6 + i)
            if tp[r + 1] < 1e-3:
                q = (r * 6 + i, r * 6 + j, (r + 1) * 6)
            faces.append(q)
    faces.append((5, 4, 3, 2, 1, 0))
    ch = Chunk(V, faces, slot, None, angle)
    if bones:
        t = np.repeat(np.linspace(0, 1, n), 6)
        ch.w = _chain_weights(t, bones)
    elif bone:
        ch.w = {bone: np.ones(len(V), F)}
    return _orient(ch)


def _chain_weights(t, bones):
    k = len(bones)
    out = {}
    x = t * k - 0.5
    for i, b in enumerate(bones):
        w = np.clip(1 - np.abs(x - i), 0, 1)
        if i == 0:
            w = np.where(x < 0, 1, w)
        if i == k - 1:
            w = np.where(x > k - 1, 1, w)
        out[b] = out.get(b, 0) + w.astype(F)
    return out


def slab(outline, thick, slot, plane="xz", bevel=0.0, center=(0, 0, 0), angle=30.0, edge=None):
    """แผ่นหนาจากเส้นรอบรูป 2D (ใบมีด โล่ ป้าย ลายไทย)
    plane 'xz' = ด้านแบนหันหน้า -Y, 'yz' = หันข้าง, 'xy' = นอนราบ
    bevel = ลบขอบให้บางลง (ใบมีดคม), edge = ช่องสีของขอบ
    """
    o = np.asarray(outline, F)
    area = 0.5 * float(np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]))
    if area < 0:
        o = o[::-1]
    n = len(o)
    h = thick / 2

    def lay(z, pts):
        return np.concatenate([pts, np.full((n, 1), z, F)], 1)

    if bevel > 0:
        nxt, prv = np.roll(o, -1, 0), np.roll(o, 1, 0)
        e1, e2 = norm(o - prv), norm(nxt - o)
        n1 = np.stack([-e1[:, 1], e1[:, 0]], 1)
        n2 = np.stack([-e2[:, 1], e2[:, 0]], 1)
        nn = norm(n1 + n2)
        sc = 1.0 / np.maximum((nn * n1).sum(1), 0.45)
        ins = o + nn * (bevel * sc)[:, None]
        V = np.concatenate([lay(h, ins), lay(0, o), lay(-h, ins)])
        faces = [tuple(range(n)), tuple(range(3 * n - 1, 2 * n - 1, -1))]
        fs = [slot, slot]
        for i in range(n):
            j = (i + 1) % n
            faces += [(n + i, n + j, j, i), (2 * n + i, 2 * n + j, n + j, n + i)]
            fs += [edge if edge is not None else slot] * 2
    else:
        V = np.concatenate([lay(h, o), lay(-h, o)])
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        fs = [slot, slot]
        for i in range(n):
            j = (i + 1) % n
            faces.append((n + i, n + j, j, i))
            fs.append(edge if edge is not None else slot)
    if plane == "xz":        # (x, y2d, z) -> (x, -z, y2d)
        V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
    elif plane == "yz":
        V = np.stack([V[:, 2], V[:, 0], V[:, 1]], 1)
    ch = Chunk(V + v3(center), faces, slot, None, angle, fslot=fs)
    return ch


def bbox(c, half, slot, bevel=0.0, rot=None, angle=30.0, taper=1.0):
    """กล่องลบเหลี่ยม  taper = สัดส่วนหน้าบนเทียบหน้าล่าง"""
    hx, hy, hz = half
    b = min(bevel, hx * 0.95, hy * 0.95, hz * 0.95)
    R = rot_xyz(rot) if rot is not None else None
    if b <= 0:
        V = np.array([[sx * hx * (taper if sz > 0 else 1), sy * hy * (taper if sz > 0 else 1), sz * hz]
                      for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)], F)
        faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    else:
        ring = [(hx - b, -hy), (hx, -hy + b), (hx, hy - b), (hx - b, hy), (-hx + b, hy), (-hx, hy - b), (-hx, -hy + b), (-hx + b, -hy)]
        inn = [(hx - b, -hy + b), (hx - b, -hy + b), (hx - b, hy - b), (hx - b, hy - b), (-hx + b, hy - b), (-hx + b, hy - b), (-hx + b, -hy + b), (-hx + b, -hy + b)]
        V, faces = [], []
        lay = [(-hz, inn, 1.0), (-hz + b, ring, 1.0), (hz - b, ring, taper), (hz, inn, taper)]
        for z, r, t in lay:
            V += [(x * t, y * t, z) for x, y in r]
        for l in range(3):
            for i in range(8):
                j = (i + 1) % 8
                q = [l * 8 + i, l * 8 + j, (l + 1) * 8 + j, (l + 1) * 8 + i]
                faces.append(tuple(q))
        faces.append(tuple(range(7, -1, -1)))
        faces.append(tuple(range(24, 32)))
        V = np.array(V, F)
        V, faces = _weld(V, faces)
    ch = Chunk(V, faces, slot, None, angle)
    return ch.xform(R, c)


def _weld(V, faces, eps=1e-5):
    key = np.round(V / eps).astype(np.int64)
    uniq, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    out = []
    for f in faces:
        g = []
        for i in f:
            j = int(inv[i])
            if not g or g[-1] != j:
                g.append(j)
        if len(g) > 1 and g[0] == g[-1]:
            g.pop()
        if len(set(g)) >= 3:
            out.append(tuple(g))
    return V[idx], out


def lathe(profile, slot, seg=16, center=(0, 0, 0), axis=None, angle=35.0, fslots=None, power=2.0, notch=None):
    """กลึงรอบแกน Z: profile = [(รัศมี, ความสูง), ...]  notch(มุม)->ตัวคูณรัศมี ใช้ทำย่อมุมไม้สิบสอง
    fslots = ช่องสีต่อช่วงความสูง"""
    th = 2 * math.pi * np.arange(seg) / seg
    ct, st = np.cos(th), np.sin(th)
    q = (np.abs(ct) ** power + np.abs(st) ** power) ** (-1.0 / power) if power != 2.0 else np.ones(seg)
    if notch is not None:
        q = q * np.array([notch(t) for t in th])
    V, faces, fs = [], [], []
    m = len(profile)
    for r, z in profile:
        V += [(max(r, 1e-5) * c * k, max(r, 1e-5) * s * k, z) for c, s, k in zip(ct, st, q)]
    for l in range(m - 1):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((l * seg + i, l * seg + j, (l + 1) * seg + j, (l + 1) * seg + i))
            fs.append(fslots[min(l, len(fslots) - 1)] if fslots else slot)
    if profile[0][0] > 1e-4:
        faces.append(tuple(range(seg - 1, -1, -1)))
        fs.append(fslots[0] if fslots else slot)
    if profile[-1][0] > 1e-4:
        faces.append(tuple((m - 1) * seg + i for i in range(seg)))
        fs.append(fslots[-1] if fslots else slot)
    V = np.array(V, F)
    key = np.round(V / 1e-5).astype(np.int64)
    if len(np.unique(key, axis=0)) < len(V):
        keep = []
        V2, f2 = V, []
        uniq, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        nfs = []
        for f, s in zip(faces, fs):
            g = []
            for i in f:
                j = int(inv[i])
                if not g or g[-1] != j:
                    g.append(j)
            if len(g) > 1 and g[0] == g[-1]:
                g.pop()
            if len(set(g)) >= 3:
                f2.append(tuple(g))
                nfs.append(s)
        V, faces, fs = V2[idx], f2, nfs
    R = basis_from_dir(axis) if axis is not None else None
    return Chunk(V, faces, slot, None, angle, fslot=fs).xform(R, center)


def pipe(pts, r, slot, seg=8, n=None, cap=True, angle=50.0):
    """ท่อกลมตามเส้นโค้ง (สายไฟ ราว ด้ามอาวุธ)  r = ค่าเดียวหรือรายการไล่"""
    pts = np.asarray(pts, F)
    n = n or max(2, len(pts) if len(pts) == 2 else len(pts) * 4)
    P = catmull(pts, n)
    rr = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r) if hasattr(r, "__len__") else np.full(n, r)
    T = norm(np.gradient(P, axis=0))
    ref = v3((0, 0, 1)) if abs(T[0][2]) < 0.9 else v3((0, 1, 0))
    x = norm(np.cross(ref, T[0]))
    V, faces = [], []
    th = 2 * math.pi * np.arange(seg) / seg
    for i in range(n):
        x = norm(x - T[i] * float(x @ T[i]))
        y = np.cross(T[i], x)
        V += [P[i] + (x * math.cos(t) + y * math.sin(t)) * rr[i] for t in th]
    for l in range(n - 1):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((l * seg + i, l * seg + j, (l + 1) * seg + j, (l + 1) * seg + i))
    if cap:
        faces.append(tuple(range(seg - 1, -1, -1)))
        faces.append(tuple((n - 1) * seg + i for i in range(seg)))
    return Chunk(np.asarray(V, F), faces, slot, None, angle)


def quad(p0, p1, p2, p3, slot):
    return Chunk(np.asarray([p0, p1, p2, p3], F), [(0, 1, 2, 3)], slot, None, 30)
