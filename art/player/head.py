"""หัว ใบหน้า ทรงผม และเครื่องประดับของผู้เล่น"""
import math

import numpy as np

from rig import BONES, H, HZ, K, M, P, S, model  # noqa: F401

Z = HZ + 0.128                               # กึ่งกลางกะโหลก (แนวตา)
SK = np.array([0.0765, 0.0980, 0.0920])      # ครึ่งขนาดกะโหลก (กว้าง ลึก สูง)
SC = np.array([0.0, 0.014, Z + 0.0210])       # ศูนย์กลางกะโหลก
C = SC.copy()

# เส้นกรอบหน้าทีละระดับ (เมตร เทียบแนวตา): ครึ่งความกว้าง / หน้าสุด / แนวกลาง / หลังสุด
_PZ = [-0.1030, -0.0995, -0.0930, -0.0830, -0.0690, -0.0520, -0.0330, -0.0110, 0.0130, 0.0370, 0.0620, 0.0850, 0.1030, 0.1130]
_PA = {
    # ชาย: กรามชัด คางมน    หญิง: แก้มเรียวกว่า คางเล็กแต่มน
    "a": [0.0040, 0.0185, 0.0295, 0.0405, 0.0510, 0.0585, 0.0635, 0.0670, 0.0710, 0.0740, 0.0725, 0.0620, 0.0420, 0.0040],
    "b": [0.0040, 0.0165, 0.0262, 0.0365, 0.0472, 0.0556, 0.0615, 0.0657, 0.0700, 0.0732, 0.0718, 0.0615, 0.0415, 0.0040],
}
_PF = [-0.0700, -0.0805, -0.0845, -0.0855, -0.0850, -0.0856, -0.0855, -0.0838, -0.0860, -0.0860, -0.0790, -0.0610, -0.0370, 0.0060]
_PC = [-0.0640, -0.0620, -0.0560, -0.0460, -0.0330, -0.0170, 0.0000, 0.0100, 0.0140, 0.0140, 0.0140, 0.0140, 0.0140, 0.0140]
_PB = [-0.0560, -0.0460, -0.0300, -0.0120, 0.0060, 0.0260, 0.0560, 0.0850, 0.1020, 0.1090, 0.1040, 0.0850, 0.0570, 0.0200]


def profile(kind="a", grow=0.0):
    """ก้อนหัวจากเส้นกรอบหน้า (คุมทรงแก้ม กราม คาง ได้ตรง ๆ)"""
    zs = np.array(_PZ)
    # เส้นโค้งลื่นผ่านทุกจุด
    zz = np.linspace(zs[0], zs[-1], 160)

    def smooth(v):
        q = np.interp(zz, zs, v)
        for _ in range(26):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        return q
    A_, F_, C_, B_ = smooth(_PA[kind]), smooth(_PF), smooth(_PC), smooth(_PB)

    def fn(Q):
        z = Q[..., 2] - Z
        zc = np.clip(z, zz[0], zz[-1])
        a = np.interp(zc, zz, A_) + grow
        c = np.interp(zc, zz, C_)
        f = c - np.interp(zc, zz, F_) + grow
        b = np.interp(zc, zz, B_) - c + grow
        dy = Q[..., 1] - c
        ry = np.where(dy < 0, f, b)
        ax, ay = np.abs(Q[..., 0]) / a, np.abs(dy) / ry
        pw = 2.0 + 0.35 * np.exp(-((zc + 0.070) / 0.035) ** 2)      # แนวกรามเหลี่ยมขึ้นเล็กน้อย
        rho = (ax ** pw + ay ** pw) ** (1 / pw)
        rad = np.sqrt(Q[..., 0] ** 2 + dy ** 2)
        rl = np.where(rho > 1e-5, rad / np.maximum(rho, 1e-5), np.minimum(a, ry))
        d = (rho - 1) * np.maximum(rl, 0.004) * 0.86
        dz = np.maximum(zz[0] - z, z - zz[-1]) - grow
        return np.where(dz > 0, np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(dz, 0) ** 2), np.maximum(d, dz)).astype(np.float32)
    g = grow + 0.004
    return S.Prim(fn, np.array([-0.080 - g, -0.095 - g, Z - 0.106 - g], np.float32), np.array([0.080 + g, 0.118 + g, Z + 0.117 + g], np.float32))


def head_sculpt(jaw=1.0):
    kind = "a" if jaw >= 1 else "b"
    s = S.Sculpt(0, voxel=0.0058, adapt=0.18)
    s.add(profile(kind), 0.01, "head")
    s.add(S.cone((0, -0.0825, Z - 0.006), (0, -0.0900, Z - 0.0385), 0.0040, 0.0046), 0.016, "head")          # สันจมูกเล็ก กลืนกับหน้า
    s.add(S.ell((0.0705, 0.018, Z - 0.014), (0.0085, 0.0175, 0.0260), (0, 8, 14)), 0.006, "head", mir=True)   # หู
    k = 1.0 if kind == "a" else 0.84
    s.add(S.cone((0, 0.020, Z - 0.170), (0, 0.020, Z - 0.045), 0.0430 * k, 0.0415 * k), 0.012, "neck")
    return s


def head_chunk(jaw=1.0, tris=1500):
    sc = head_sculpt(jaw)
    ch = sc.mesh()
    if sum(len(f) - 2 for f in ch.f) > tris:
        ch = M._decimate(ch, tris, sc)
    # เงาหน้าสะอาดแบบอนิเมะ: ใช้ทิศผิวของทรงรีแทนผิวจริงบริเวณหน้า
    e = S.norm((ch.v - np.array([0, 0.02, Z - 0.01], np.float32)) / np.array([0.86, 1.05, 1.30], np.float32) ** 2)
    f = np.clip((-ch.v[:, 1] - 0.005) / 0.05, 0, 1) * np.clip((ch.v[:, 2] - (Z - 0.098)) / 0.02, 0, 1)
    f = (f * 0.88)[:, None].astype(np.float32)
    ch.n = S.norm(ch.n * (1 - f) + e * f)
    w = ch.w["neck"].copy() if "neck" in ch.w else np.zeros(len(ch.v), np.float32)
    ch.w = {"head": 1 - np.clip(w * (ch.v[:, 2] < Z - 0.078), 0, 1), "neck": np.clip(w * (ch.v[:, 2] < Z - 0.078), 0, 1)}
    return sc, ch


FACE = (-0.0705, 0.0705, Z - 0.0845, Z + 0.0565)   # กรอบภาพหน้า (x0, x1, z0, z1)


def face_patch(sc, n=20):
    """แผ่นหน้าแนบผิว UV 0..1 เกมวาดตา คิ้ว ปาก ลงแผ่นนี้"""
    x0, x1, z0, z1 = FACE
    X, Zz = np.meshgrid(np.linspace(x0, x1, n), np.linspace(z0, z1, n))
    Pt = np.stack([X.reshape(-1), np.full(n * n, -0.20), Zz.reshape(-1)], 1).astype(np.float32)
    for _ in range(40):
        Pt[:, 1] += np.clip(sc.dist(Pt), -0.02, 0.03) * 0.9
    ok = Pt[:, 1] < -0.012
    N = sc.grad(Pt)
    e = S.norm((Pt - np.array([0, 0.02, Z - 0.01], np.float32)) / np.array([0.86, 1.05, 1.30], np.float32) ** 2)
    Pt = Pt + N * 0.0016
    faces, uv = [], []
    for j in range(n - 1):
        for i in range(n - 1):
            q = (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
            if all(ok[k] for k in q):
                faces.append(q)
                uv += [((k % n) / (n - 1), (k // n) / (n - 1)) for k in q]
    used = sorted({k for f in faces for k in f})
    mp = {k: i for i, k in enumerate(used)}
    ch = S.Chunk(Pt[used], [tuple(mp[k] for k in f) for f in faces], 0, e[used], weights={"head": np.ones(len(used), np.float32)})
    return ch, np.array(uv, np.float32)


# ---------------------------------------------------------------- ผม
def cap(grow=0.012, low=-0.065, front=0.056, tris=520):
    """ฐานผมแนบกะโหลก  low = ชายผมหลัง  front = แนวไรผมหน้า (เทียบ Z)"""
    s = S.Sculpt(2, voxel=0.0085, adapt=0.3)
    s.add(S.ell(tuple(SC), tuple(SK + grow)), 0.02, "head")
    s.add(S.ell((0, 0.044, Z - 0.030), (0.066 + grow * 0.6, 0.058 + grow, 0.062)), 0.030, "head")
    s.cut(S.box((0, -0.115, Z - 0.060 + front), (0.072, 0.085, 0.080), 0.03), 0.02)
    s.cut(S.box((0.092, -0.060, Z - 0.070), (0.05, 0.072, 0.075), 0.02), 0.015, mir=True)
    s.cut(S.halfspace((0, 0, Z + low), (0, 0.12, 1), 2), 0.012)
    return s, tris


def hz(z):
    """แปลงระดับผม (ค่าที่ใช้เขียนทรงผม) เป็นความสูงจริงเทียบแนวตา"""
    return 0.0215 + (z - 0.034) * 0.93 + (0.012 if z < 0.03 else 0.012 * max(0.0, (0.09 - z) / 0.06))


def on(a, z, r=1.0, out=0.010):
    """จุดบนผิวกะโหลก  a = มุมรอบหัวองศา (0 = หน้า, 90 = ซ้าย, 180 = หลัง)  z = สูงเทียบ Z"""
    t = math.radians(a)
    z = hz(z)
    zz = (Z + z - SC[2]) / (SK[2] + out)
    k = math.sqrt(max(0.0, 1 - min(1, zz * zz)))
    return np.array([math.sin(t) * (SK[0] + out) * k * r, SC[1] - math.cos(t) * (SK[1] + out) * k * r, Z + z])


def lock(m, pts, w, slot=2, th=0.022, side=None, bones=None, n=6, taper=(0.75, 1.0, 0.72, 0.0), mir=False):
    pts = [np.asarray(p, float) for p in pts]
    if side is None:
        r = pts[0] - C
        side = np.cross(pts[-1] - pts[0], r)
        if np.linalg.norm(side) < 1e-6:
            side = (1, 0, 0)
    m.add(S.strand(pts, w, th, slot, side=S.norm(side), n=n, taper=taper, bones=bones, bone=None if bones else "head"), bone=None if bones else "head", mir=mir)


def tuft(m, a, z0, z1, w, out=0.030, sweep=0.0, slot=2, flare=0.0, th=0.024, n=6, drop=None):
    """ปอยผมจากจุดบนหัวไหลลงตามกะโหลก  a = มุม, z0 -> z1 ความสูงโคน/ปลาย, sweep = ปัดข้าง (องศา), flare = ปลายงอนออก"""
    z0 = z0 + 0.012 if z0 > 0.10 else z0
    p0, p1 = on(a, z0, 0.96), on(a + sweep * 0.45, (z0 + z1) / 2 + 0.004, 1.0 + out * 1.5)
    e = on(a + sweep, z1 if z1 > -0.055 else -0.055, 1.0 + out * 1.3 + flare * 6.0)
    e[2] = Z + hz(z1)
    lock(m, [p0, p1, e], w, slot, th * 0.9, n=n)


def bangs(kind, m):
    """หน้าม้า"""
    if kind == 1:      # ปัดข้างยาว ปอยใหญ่คาดหน้าผาก
        for a, z1, w, sw in ((-46, -0.042, 0.050, -14), (-26, 0.006, 0.052, -20), (-6, 0.004, 0.056, -26), (16, -0.012, 0.054, -22), (36, -0.030, 0.046, 6), (54, -0.060, 0.042, 6)):
            tuft(m, a, 0.120, z1, w, 0.022, sw)
        tuft(m, 6, 0.125, 0.010, 0.026, 0.066, -34, 4)
    elif kind == 2:    # แหลมกระจาย
        for a, z1, w, sw in ((-56, -0.050, 0.044, -4), (-36, -0.008, 0.044, 6), (-18, 0.000, 0.042, -6), (0, -0.016, 0.040, 4), (18, 0.002, 0.042, 8), (37, -0.012, 0.044, -6), (57, -0.048, 0.044, 4)):
            tuft(m, a, 0.118, z1, w, 0.024, sw)
    elif kind == 3:    # หน้าม้าตรงหนา
        for i, a in enumerate((-52, -35, -18, 0, 18, 35, 52)):
            tuft(m, a, 0.115, -0.004 - 0.028 * (abs(a) > 45), 0.050, 0.018, 0, th=0.020)
    elif kind == 4:    # แสกกลาง
        for s in (-1, 1):
            tuft(m, 10 * s, 0.125, 0.020, 0.044, 0.028, 34 * s)
            tuft(m, 26 * s, 0.120, -0.020, 0.050, 0.030, 30 * s)
            tuft(m, 48 * s, 0.105, -0.075, 0.044, 0.026, 12 * s)
        lock(m, [on(3, 0.132, 0.98), on(6, 0.090, 1.07), on(16, 0.040, 1.09)], 0.018, 4)
    elif kind == 5:    # เสยขึ้น
        for a in (-44, -22, 0, 22, 44):
            p = on(a, 0.085, 0.98)
            lock(m, [p, p + (math.sin(math.radians(a)) * 0.010, -0.016, 0.034), p + (math.sin(math.radians(a)) * 0.022, 0.060, 0.052)], 0.050, 2, 0.022)
        tuft(m, 34, 0.110, 0.010, 0.026, 0.030, 8)
    elif kind == 6:    # ปิดตาข้างเดียว
        for a, z1, w, sw in ((-50, -0.056, 0.044, -2), (-30, -0.004, 0.050, -12), (-8, -0.006, 0.054, 10), (12, -0.046, 0.058, 10), (32, -0.066, 0.052, 6), (52, -0.080, 0.044, 0)):
            tuft(m, a, 0.120, z1, w, 0.024, sw)
        tuft(m, 22, 0.122, -0.030, 0.026, 0.064, 8, 4)


def backs(kind, m):
    """ผมด้านหลัง"""
    long = ["head", "hair1", "hair2"]
    if kind == 1:      # สั้นไล่ชั้น ปลายแตก
        for a, l, up in ((0, 0.150, 0.030), (-34, 0.140, 0.022), (34, 0.142, 0.026), (-64, 0.120, 0.010), (64, 0.122, 0.012)):   # บนหัว ปัดไปหลัง
            t = math.radians(a)
            p0 = on(a, 0.098, 0.97)
            top = np.array([math.sin(t) * 0.044, 0.016, Z + 0.1235 + up * 0.35])
            e = np.array([math.sin(t) * 0.078, 0.102, Z + 0.078 + up * 0.7])
            lock(m, [p0, top, e], 0.066, 2, 0.022, n=7, taper=(0.55, 1.0, 0.85, 0.0))
        for r_, (z0, z1, n, fl, w) in enumerate(((0.112, 0.030, 8, 0.030, 0.064), (0.060, -0.030, 9, 0.026, 0.056), (0.005, -0.078, 7, 0.020, 0.046))):
            for i in range(n):
                a = 74 + 212 * (i + 0.5 * (r_ % 2)) / (n - 0.5)
                tuft(m, a, z0, z1 - 0.012 * (i % 2), w, (0.020, 0.038)[(i + r_) % 2], 12 if (i + r_) % 2 else -9, flare=fl * (1.3 if i % 2 else 0.7), th=0.026)
    elif kind == 2:    # อันเดอร์คัต เรียบแนบ ผมบนยาว
        for i in range(6):
            a = 100 + 160 * i / 5
            tuft(m, a, 0.115, 0.026, 0.058, 0.016, 0)
        for i in range(7):
            a = 78 + 204 * i / 6
            tuft(m, a, 0.030, -0.058, 0.044, 0.004, 0, 3, th=0.012)
    elif kind == 3:    # วูล์ฟคัต ยาวประบ่า ปลายกระดก
        for r_, (z0, z1, n, fl) in enumerate(((0.110, 0.000, 7, 0.020), (0.050, -0.070, 8, 0.020), (0.000, -0.125, 7, 0.030))):
            for i in range(n):
                a = 66 + 228 * (i + 0.25 * r_) / (n - 0.5)
                tuft(m, a, z0, z1 - 0.014 * (i % 2), 0.056, (0.022, 0.040)[(i + r_) % 2], 8 if a < 180 else -8, flare=fl * (1.4 if i % 2 else 0.8))
        for s in (-1, 1):
            tuft(m, 72 * s, 0.020, -0.130, 0.034, 0.018, -4 * s)
    elif kind == 4:    # บ๊อบเท่าคาง
        for i in range(13):
            a = 58 + 244 * i / 12
            tuft(m, a, 0.110, -0.098 - 0.012 * math.cos(math.radians(a)), 0.062, 0.030, 0, th=0.022)
        for s in (-1, 1):
            tuft(m, 58 * s, 0.060, -0.112, 0.040, 0.022, -10 * s)
    elif kind == 5:    # ยาวตรงถึงกลางหลัง
        for i in range(9):
            a = 100 + 160 * i / 8
            p0, p1 = on(a, 0.112, 0.97), on(a, 0.000, 1.06)
            x = math.sin(math.radians(a)) * 0.086
            e = np.array([x * 1.0, 0.104 + 0.014 * math.cos(i * 2.2), Z - 0.235])
            e2 = np.array([x * 1.15, 0.135 + 0.010 * math.cos(i * 1.3), Z - 0.440 - 0.022 * math.sin(i * 2.6)])
            lock(m, [p0, p1, e, e2], 0.060, 2 if i % 3 else 3, 0.024, bones=long, n=9, taper=(0.7, 1, 1, 0.75, 0.0))
        for s in (-1, 1):
            tuft(m, 74 * s, 0.050, -0.160, 0.034, 0.016, -2 * s)
    elif kind == 6:    # หางม้าสูง
        for i in range(11):
            a = 62 + 236 * i / 10
            p = on(a, -0.045 if 100 < a < 260 else 0.0, 0.99)
            lock(m, [p, on(a, 0.050, 1.03), np.array([0, 0.104, Z + 0.070])], 0.056, 2, 0.018, taper=(0.5, 1, 0.8, 0.35))
        k = np.array([0, 0.113, Z + 0.072])
        m.add(S.lathe([(0.020, -0.012), (0.026, 0), (0.020, 0.012)], 13, 10, tuple(k), axis=(0, 1, 0.25)), bone="head")
        for i, (dx, l) in enumerate(((0, 0.46), (-0.045, 0.40), (0.045, 0.41), (-0.022, 0.44), (0.024, 0.34))):
            lock(m, [k, k + (dx * 0.8, 0.075, 0.010), k + (dx * 1.3, 0.095, -l * 0.5), k + (dx * 0.9, 0.060 + 0.02 * (i % 2), -l)], 0.062, (2, 2, 2, 3, 4)[i], 0.040, side=(1, 0, 0), bones=["hair1", "hair1", "hair2"], n=9, taper=(0.4, 1, 1, 0.7, 0))
    elif kind == 7:    # เปียข้าง/เปียหลัง
        for i in range(11):
            a = 62 + 236 * i / 10
            lock(m, [on(a, 0.100, 0.98), on(a, 0.0, 1.05), np.array([0.0 + 0.02 * math.sin(math.radians(a)), 0.100, Z - 0.075])], 0.058, 2, 0.020, taper=(0.6, 1, 0.8, 0.4))
        z0 = Z - 0.075
        for i in range(9):
            t = i / 8
            r = 0.030 * (1 - 0.45 * t)
            c = np.array([0.010 * (-1) ** i, 0.104 + 0.036 * math.sin(t * 2.4), z0 - 0.045 * i])
            m.add(S.lathe([(0.0, -0.034), (r, -0.012), (r * 0.95, 0.012), (0.0, 0.034)], 2 if i % 2 else 3, 8, tuple(c), axis=(0.55 * (-1) ** i, 0.1, 1)), bone="head" if i < 1 else ("hair1" if i < 5 else "hair2"))
        m.add(S.lathe([(0.014, -0.012), (0.018, 0), (0.014, 0.012)], 13, 8, (0, 0.128, z0 - 0.40)), bone="hair2")
        lock(m, [(0, 0.128, z0 - 0.40), (0.006, 0.130, z0 - 0.44), (0, 0.124, z0 - 0.49)], 0.034, 2, 0.022, side=(1, 0, 0), bones=["hair2"], n=4, taper=(0.5, 1, 0))
    elif kind == 8:    # มวยสูง
        for i in range(11):
            a = 62 + 236 * i / 10
            p = on(a, -0.045 if 100 < a < 260 else 0.0, 0.99)
            lock(m, [p, on(a, 0.060, 1.03), np.array([0, 0.052, Z + 0.112])], 0.056, 2, 0.016, taper=(0.5, 1, 0.8, 0.4))
        b = S.Sculpt(2, voxel=0.010, adapt=0.3)
        b.add(S.ell((0, 0.056, Z + 0.140), (0.042, 0.042, 0.034)), 0.02, "head").add(S.torus((0, 0.056, Z + 0.133), 0.034, 0.015, (10, 0, 0)), 0.010, "head")
        m.sculpt(b, tris=320, field=False)
        m.add(S.lathe([(0.030, -0.007), (0.036, 0), (0.030, 0.007)], 13, 12, (0, 0.052, Z + 0.114), axis=(0, 0.2, 1)), bone="head")
        m.add(S.pipe([(-0.085, 0.064, Z + 0.150), (0.085, 0.050, Z + 0.134)], (0.0030, 0.0045), 21, 6), bone="head")
        for s in (-1, 1):
            tuft(m, 66 * s, 0.010, -0.120, 0.022, 0.012, -4 * s)


ACC = {}


def acc(name):
    def deco(fn):
        ACC[name] = fn
        return fn
    return deco


@acc("band")      # ผ้าคาดหัว ชายปลิว
def _band(m):
    m.add(S.loft([dict(c=(0, 0.012, Z + 0.050 + d), r=(0.0945 + g, 0.1155 + g), rot=(-7, 0, 0)) for d, g in ((-0.014, -0.001), (0.0, 0.003), (0.014, -0.001))], 13, 22, thick=0.004), bone="head")
    for s in (-1, 1):
        lock(m, [(0.012 * s, 0.126, Z + 0.060), (0.030 * s, 0.165, Z - 0.03), (0.022 * s, 0.180, Z - 0.17)], 0.030, 13, 0.006, side=(1, 0, 0), bones=["hair1", "hair2"], taper=(0.6, 1, 1, 0.3))


@acc("mask")      # หน้ากากครึ่งล่างแล็กเกอร์ดำ ลายทอง: ผิวตาข่ายที่ยิงเส้นไปแนบหน้าจริง จึงแนบสนิททุกจุด
def _mask(m):
    f = S.Sculpt(22, voxel=0.01)
    f.add(profile("a"), 0.01, "head").add(S.cone((0, -0.0825, Z - 0.006), (0, -0.0900, Z - 0.0385), 0.0040, 0.0046), 0.016, "head")
    o = np.array([0, -0.006, Z - 0.052])

    def skin(th, el, off):
        """จุดที่ห่างผิวหน้า off เมตร  th = องศาซ้ายขวาจากหน้าตรง  el = องศาเงย"""
        a, e = math.radians(th), math.radians(el)
        d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        lo, hi = 0.02, 0.20
        for _ in range(26):
            t = (lo + hi) / 2
            if float(f.dist((o + d * t)[None, :].astype(np.float32))[0]) < off:
                lo = t
            else:
                hi = t
        return o + d * lo

    def top(th):
        k = abs(th) / 84
        return 17.5 - 17 * min(1, k * 2.1) ** 1.6 + 13 * max(0, k - 0.45) ** 1.2      # คร่อมสันจมูก เว้าใต้ตา แล้วเชิดขึ้นหาหู

    def low(th):
        k = abs(th) / 84
        return -47 + 21 * k ** 1.5
    U = [-84, -72, -60, -48, -37, -27, -18, -9, 0, 9, 18, 27, 37, 48, 60, 72, 84]
    W, V, F = 7, [], []
    for th in U:
        for j in range(W):
            t = j / (W - 1)
            V.append(skin(th, top(th) + (low(th) - top(th)) * t, 0.0052))
    n = len(U)
    for i in range(n - 1):
        for j in range(W - 1):
            a, b = i * W + j, (i + 1) * W + j
            F.append((a, a + 1, b + 1, b))
    ring = [i * W for i in range(n)] + [(n - 1) * W + j for j in range(1, W)] + [i * W + W - 1 for i in range(n - 2, -1, -1)] + [j for j in range(W - 2, 0, -1)]
    base = len(V)
    for k in ring:
        i, j = divmod(k, W)
        V.append(skin(U[i], top(U[i]) + (low(U[i]) - top(U[i])) * j / (W - 1), 0.0006))
    for q in range(len(ring)):
        r = (q + 1) % len(ring)
        F.append((ring[q], ring[r], base + r, base + q))
    m.add(S.Chunk(np.array(V), F, 22, angle=60), bone="head")
    m.add(S.pipe([skin(th, top(th) - 0.8, 0.0056) for th in U], 0.0017, 21, 5, len(U)), bone="head")      # ขอบบนทอง
    for s in (-1, 1):      # รอยแสยะสองข้าง
        m.add(S.pipe([skin(s * th, el, 0.0056) for th, el in ((5, -25), (16, -23.5), (30, -17), (44, -9), (55, -7))], (0.0012, 0.0021, 0.0004), 21, 5, 9), bone="head")
        m.add(S.pipe([skin(s * th, el, 0.0056) for th, el in ((9, -33), (22, -31), (36, -24))], (0.0004, 0.0016, 0.0004), 21, 5, 6), bone="head")


@acc("glasses")   # แว่นทรงเหลี่ยม
def _glasses(m):
    for s in (-1, 1):
        o = [(0.011 * s, -0.013), (0.050 * s, -0.014), (0.055 * s, 0.011), (0.009 * s, 0.013)]
        for i in range(4):
            a, b = o[i], o[(i + 1) % 4]
            m.add(S.pipe([(a[0], -0.1060 + abs(a[0]) * 0.34, Z - 0.009 + a[1]), (b[0], -0.1060 + abs(b[0]) * 0.34, Z - 0.009 + b[1])], 0.0019, 20, 5), bone="head")
        m.add(S.pipe([(0.055 * s, -0.087, Z + 0.000), (0.079 * s, 0.004, Z + 0.002)], 0.0017, 20, 5), bone="head")
    m.add(S.pipe([(-0.010, -0.1025, Z - 0.002), (0.010, -0.1025, Z - 0.002)], 0.0017, 20, 5), bone="head")


@acc("earring")   # ต่างหูทองห้อย
def _earring(m):
    m.add(S.lathe([(0.0, -0.030), (0.007, -0.020), (0.004, -0.006), (0.0, 0.0)], 21, 7, (0.0795, 0.011, Z - 0.043)), bone="head", mir=True)
    m.add(S.lathe([(0.0, -0.005), (0.005, 0.0), (0.0, 0.005)], 24, 6, (0.0795, 0.011, Z - 0.077)), bone="head", mir=True)


@acc("horn")      # เขาเงาคู่เล็ก เรืองปลาย
def _horn(m):
    for s in (-1, 1):
        m.add(S.pipe([(0.042 * s, -0.046, Z + 0.088), (0.062 * s, -0.066, Z + 0.130), (0.056 * s, -0.050, Z + 0.168)], (0.013, 0.010, 0.001), 22, 7, 8), bone="head")
        m.add(S.lathe([(0.0135, -0.003), (0.0145, 0), (0.0135, 0.003)], 24, 8, (0.049 * s, -0.054, Z + 0.103), axis=(0.35 * s, -0.4, 0.9)), bone="head")


@acc("flower")    # ดอกไม้ทัดหู (ดอกคิดเอง)
def _flower(m):
    c = np.array([0.099, -0.027, Z + 0.036])
    R = S.basis_from_dir((0.85, -0.45, 0.25))
    for i in range(6):
        a = 2 * math.pi * i / 6
        o = [(-0.006, 0.004), (0.006, 0.004), (0.011, 0.020), (0, 0.032), (-0.011, 0.020)]
        ch = S.slab([(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in o], 0.003, 14 if i % 2 else 13, "xy", 0.001)
        m.add(ch.xform(R @ S.rot_xyz((0, 0, 0)), c), bone="head")
    m.add(S.lathe([(0.0, 0.010), (0.007, 0.004), (0.007, -0.002)], 21, 8).xform(R, c), bone="head")
