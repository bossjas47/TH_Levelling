"""โครงกระดูกผู้เล่น (ใช้ร่วมกันทุกอาชีพ ทุกทรงร่าง) + ตัวช่วยปั้นชุด

ช่องสีผู้เล่น (เกมเปลี่ยนสีได้):
  0 ผิว  1 ผิวเงา/ริมฝีปาก  2 ผม  3 ผมเงา  4 ปลายผม/ไฮไลต์
  5 ผ้าหลัก  6 ผ้าหลักเข้ม  7 ผ้ารอง  8 ผ้ารองเข้ม                (ผู้เล่นเลือกสี)
  9 ผ้าใน  10 หนัง  11 หนังเข้ม  12 ผ้าพัน  13 ผ้าเน้น  14 ขาว  15 ดำ  16-19 ของเฉพาะอาชีพ
  20 เหล็ก  21 ทอง  22 แล็กเกอร์ดำ  23 คมดาบ   24 แสงประจำตัว  25 แสงประจำตัวอ่อน  26-31 เรืองแสงอื่น
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402,F401
import humanoid as HU  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

H = 1.70
K = H / 1.72
BONES = HU.human_bones(H, shoulder=0.150, hip=0.084, arm=0.98, leg=1.03, extra=True)
_z = BONES["chest"][2][2]
BONES["scarf1"] = ("chest", (0, 0.080 * K, _z + 0.005), (0, 0.150 * K, _z - 0.13))
BONES["scarf2"] = ("scarf1", (0, 0.150 * K, _z - 0.13), (0, 0.190 * K, _z - 0.32))
for _s in (".L", ".R"):                      # กระดูกเสริมที่มือ: สายธนู ลูกธนู กระดิ่ง  (แกน +Y ของกระดูก = ทิศเข้าหาตัวผู้ถือ เลื่อนด้วย fk "loc:prop.L")
    _R, _g = HU.grip_frame(BONES, _s)
    BONES["prop" + _s] = ("grip" + _s, tuple(_g), tuple(_g + _R[:, 1] * 0.10))
P = {n: np.array(b[1], float) for n, b in BONES.items()}
T = {n: np.array(b[2], float) for n, b in BONES.items()}
HZ = float(P["head"][2])                     # ความสูงฐานกะโหลก

BASE_PAL = {
    0: "#f0c3a0", 1: "#c98a72", 2: "#2b2836", 3: "#1b1924", 4: "#5a4f78", 5: "#3b4668", 6: "#262d47", 7: "#a63a3a", 8: "#6d2630",
    9: "#4a4a57", 10: "#6b4b38", 11: "#3f2d26", 12: "#b9ab93", 13: "#c2503f", 14: "#ece7dc", 15: "#17161d",
    20: "#9aa0b0", 21: "#c99a45", 22: "#1e1a24", 23: "#d6dcea", 24: "#ffb648", 25: "#ffd890", 26: "#ff5a4a", 27: "#8fe8ff",
}

# สัดส่วนสองทรงร่าง: a = ไหล่กว้าง  b = เพรียว
BODY = {
    "a": dict(muscle=1.0, slim=1.0, bust=0.0, waist=0.98, hipw=0.98),
    "b": dict(muscle=0.84, slim=0.87, bust=0.92, waist=0.84, hipw=1.08),
}


def body(bt, slot=0, parts=None, voxel=0.012, tris=None, **kw):
    """เนื้อตัวตามทรงร่าง (เฉพาะส่วนที่โผล่พ้นชุด)"""
    o = {**BODY[bt], **kw}
    return HU.body_sculpt(BONES, slot, voxel=voxel, parts=parts or "all", adapt=0.35, **o)


def tw(bt, z):
    """ครึ่งความกว้าง/ครึ่งความลึกของลำตัวที่ความสูง z (ใช้ทำเสื้อให้พอดีตัว)"""
    a = bt == "a"
    zs = [0.80 * K, 0.93 * K, 1.03 * K, 1.12 * K, 1.24 * K, 1.32 * K, 1.385 * K]
    wx = [0.150, 0.146, 0.122, 0.120, 0.150, 0.158, 0.085] if a else [0.152, 0.150, 0.108, 0.103, 0.126, 0.136, 0.070]
    wy = [0.108, 0.106, 0.092, 0.092, 0.112, 0.100, 0.072] if a else [0.110, 0.108, 0.080, 0.080, 0.112, 0.090, 0.062]
    return float(np.interp(z, zs, wx)) * K, float(np.interp(z, zs, wy)) * K


def ring(bt, z, grow=0.012, bone=None, dy=0.0, **kw):
    """วงแหวนผ้ารอบลำตัวที่ความสูง z (เมตรจริง) ใช้กับ S.loft"""
    rx, ry = tw(bt, z)
    g = dict(c=(0, dy + 0.002, z), r=(rx + grow, ry + grow), **kw)
    if bone is None:
        c, s, h = P["chest"][2], P["spine"][2], P["hips"][2]
        if z >= c + 0.02:
            bone = "chest"
        elif z >= s:
            t = min(1, max(0, (z - s) / (c + 0.02 - s)))
            bone = {"chest": t, "spine": 1 - t}
        elif z >= h:
            t = (z - h) / (s - h)
            bone = {"spine": t, "hips": 1 - t}
        else:
            bone = "hips"
    g["bone"] = bone
    return g


def limb(a, b, t):
    return P[a] * (1 - t) + P[b] * t


def sleeve(rad, t0=0.0, t1=1.0, slot=5, thick=0.007, seg=12, zwob=None, side=".L"):
    """แขนเสื้อ  rad = รัศมีไล่จากไหล่ไปข้อมือ  t0..t1 = ช่วงของแขน (0 = ไหล่, 0.5 = ศอก, 1 = ข้อมือ)"""
    u, f, h = P["upperarm" + side], P["forearm" + side], P["hand" + side]
    d1, d2 = S.norm(f - u), S.norm(h - f)
    n = max(3, len(rad) * 2 - 1)
    rs = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rad)), rad)
    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * i / (n - 1)
        if t <= 0.5:
            c, d = u + (f - u) * (t * 2), d1
        else:
            c, d = f + (h - f) * (t * 2 - 1), d2
        w = float(np.clip((t - 0.42) / 0.16, 0, 1))
        if 0 < w < 1:
            d = S.norm(d1 * (1 - w) + d2 * w)
        g = dict(c=c, r=float(rs[i]), dir=d, bone={"upperarm" + side: 1 - w, "forearm" + side: w} if 0 < w < 1 else ("upperarm" + side if w == 0 else "forearm" + side))
        if zwob is not None and i == n - 1:
            g["zwob"] = zwob
        out.append(g)
    return S.loft(out, slot, seg, thick=thick, angle=60)


def trouser(rad, t0=0.02, t1=1.0, slot=9, seg=12, thick=0.0, side=".L", zwob=None):
    """ขากางเกง  rad ไล่จากต้นขาถึงข้อเท้า"""
    a, b, c = P["thigh" + side], P["shin" + side], P["foot" + side]
    n = max(4, len(rad) * 2 - 1)
    rs = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rad)), rad)
    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * i / (n - 1)
        p = a + (b - a) * (t * 2) if t <= 0.5 else b + (c - b) * (t * 2 - 1)
        w = float(np.clip((t - 0.43) / 0.14, 0, 1))
        hb = float(np.clip((0.10 - t) / 0.10, 0, 1)) * 0.6
        bn = {"thigh" + side: (1 - w) * (1 - hb), "shin" + side: w, "hips": hb}
        g = dict(c=p + np.array([0, 0.004, 0]), r=(float(rs[i]), float(rs[i]) * 1.04), bone={k: v for k, v in bn.items() if v > 0.01})
        if zwob is not None and i == n - 1:
            g["zwob"] = zwob
        out.append(g)
    return S.loft(out, slot, seg, thick=thick, angle=60)


def pelvis(bt, slot=9, grow=0.010):
    """ส่วนสะโพกของกางเกง"""
    z1, z0 = P["spine"][2] - 0.02, P["thigh.L"][2] - 0.055
    return S.loft([ring(bt, z1, grow, "hips"), ring(bt, (z0 + z1) / 2, grow, "hips"), dict(c=(0, 0.004, z0), r=(tw(bt, z0)[0] * 0.98, tw(bt, z0)[1] * 0.92), bone="hips"),
                   dict(c=(0, 0.006, z0 - 0.045), r=(0.085, 0.060), bone="hips")], slot, 16, angle=60)


def boots(top=0.34, slot=10, sole=11, r=(0.062, 0.052), cuff=None, side=".L"):
    """รองเท้าบูต  top = ความสูงขอบบน (เมตร)"""
    f, sh = P["foot" + side], P["shin" + side]
    s = S.Sculpt(slot, voxel=0.0125, adapt=0.35)
    t = (top - f[2]) / (sh[2] - f[2])
    p = f + (sh - f) * t
    s.add(S.cone(f + (0, 0.004, 0), p, r[1] * 0.92, r[0]), 0.02, "shin" + side)
    s.add(S.ell(f + (0, 0.012, -0.035), (0.040, 0.050, 0.046)), 0.025, "foot" + side)
    s.add(S.ell(f + (0.004, -0.078, -0.050), (0.047, 0.100, 0.036)), 0.035, "foot" + side)
    s.cut(S.halfspace((0, 0, 0.004), (0, 0, 1), 3), 0.004)
    s.cut(S.halfspace((0, 0, top - 0.004), (0, 0, -1), 3), 0.004)
    return s


def sole(slot=11, side=".L"):
    f = P["foot" + side]
    o = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        w = 0.052 + 0.004 * math.cos(a)
        y = math.sin(a)
        o.append((f[0] + 0.004 + math.cos(a) * w * (1.0 if y < 0 else 0.86), f[1] - 0.036 + y * 0.150))
    return S.slab(o, 0.024, slot, "xy", 0.004, (0, 0, 0.012))


def model(name, pal=None, ao=0.55):
    return M.Model(name, {**BASE_PAL, **(pal or {})}, ao=ao)


def _ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def skirt(bt, z0, z1, slot, lining=None, arc=(-55, 235), grow=0.02, flare=0.10, seg=None, rows=7, thick=0.007, hem=None, wave_=0.0, follow=1.0, back=0.0):
    """ชายเสื้อโค้ต/กระโปรง/ผ้าหน้า  ทิ้งตัวจากเอว z0 ถึงชาย z1 (เมตร)  อ่อนตัวตามขาและสะบัดด้วยกระดูก coat1/coat2
    arc   มุมองศา 0 = ซ้ายตัวละคร(+X) 90 = หลัง 180 = ขวา 270 = หน้า  (ค่าเริ่มต้น = เปิดหน้า)
    hem   ฟังก์ชัน(มุมองศา) -> เมตรที่ชายยาวขึ้น(-)/สั้นลง(+)      flare = บานออกเท่าไรที่ชาย
    back  ดันชายไปด้านหลังเพิ่ม (เมตร)      follow = ตามขามากแค่ไหน (0..1)"""
    a0, a1 = arc
    seg = seg or max(4, int(abs(a1 - a0) / 18))
    th = np.linspace(a0, a1, seg + 1)
    V, W = [], {}

    def put(name, i, w):
        if w > 0.004:
            W.setdefault(name, np.zeros((rows + 1) * (seg + 1), np.float32))[i] = w
    for r in range(rows + 1):
        t = r / rows
        for j, a in enumerate(th):
            z = z0 + (z1 + (hem(a) if hem else 0) - z0) * t
            rx, ry = tw(bt, max(z, 0.86 * K))
            g = grow + flare * t ** 1.15 + wave_ * t * math.cos(math.radians(a) * 7)
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            V.append((c * (rx + g), s * (ry + g) + back * t * max(0, s) + 0.002, z))
            i = r * (seg + 1) + j
            hw = 1 - float(_ss(0.02, 0.42, t))
            rest = 1 - hw
            bs = float(_ss(0.05, 0.75, s))
            u = float(_ss(0.40, 0.85, t))
            leg = (0.80 if s < 0 else 0.62) * follow
            L = float(_ss(-0.28, 0.28, c))
            sd = rest * (1 - bs)
            put("coat1", i, rest * bs * (1 - u) + sd * (1 - leg) * 0.5)
            put("coat2", i, rest * bs * u)
            put("thigh.L", i, sd * leg * L)
            put("thigh.R", i, sd * leg * (1 - L))
            put("hips", i, hw + sd * (1 - leg) * 0.5)
    V = np.asarray(V, np.float32)
    m = seg + 1
    f = [(r * m + j, (r + 1) * m + j, (r + 1) * m + j + 1, r * m + j + 1) for r in range(rows) for j in range(seg)]
    if a1 > a0:
        f = [tuple(reversed(q)) for q in f]
    N = S._vnormals(V, f)
    # หันออกจากแกนตัว
    if float((N[:, 0] * V[:, 0] + N[:, 1] * V[:, 1]).sum()) < 0:
        f = [tuple(reversed(q)) for q in f]
        N = -N
    n = len(V)
    F2 = [tuple(reversed([i + n for i in q])) for q in f]
    E = []
    top = [j for j in range(m)]
    bot = [rows * m + j for j in range(m)]
    lf = [r * m for r in range(rows + 1)]
    rt = [r * m + m - 1 for r in range(rows + 1)]
    for ln in (top, bot, lf, rt):
        for i in range(len(ln) - 1):
            a, b = ln[i], ln[i + 1]
            E += [(a, b, b + n, a + n)]
    # ขอบชายผ้าหันถูกด้าน
    VV = np.concatenate([V, V - N * thick])
    ctr = VV.mean(0)
    EE = []
    for q in E:
        p = VV[list(q)]
        nn = np.cross(p[1] - p[0], p[2] - p[0])
        EE.append(q if float(nn @ (p.mean(0) - ctr)) >= 0 else tuple(reversed(q)))
    li = slot if lining is None else lining
    return S.Chunk(VV, f + F2 + EE, slot, None, 60, weights={k: np.concatenate([w, w]) for k, w in W.items()}, fslot=[slot] * len(f) + [li] * len(F2) + [slot] * len(EE))


def vest(bt, slot, z0=None, z1=None, grow=0.018, arc=None, thick=0.008, seg=18, neck=(0.062, 0.054), wob=None):
    """เสื้อลำตัว  z0 ชายล่าง z1 ช่วงอก (ขอบบนเก็บเข้าคอ)  arc=(-60,240) = เปิดหน้า"""
    c = P["chest"][2]
    z0 = P["hips"][2] - 0.02 if z0 is None else z0
    zz = [z0, (z0 + P["spine"][2]) / 2, P["spine"][2] + 0.04, c + 0.02, c + 0.09, c + 0.145]
    r = [ring(bt, z, grow + (0, -0.002, -0.002, 0.000, 0.005, 0.012)[i]) for i, z in enumerate(zz)]
    if neck:
        r.append(dict(c=(0, 0.006, c + 0.188), r=neck, bone="chest"))
    if wob:
        for g in r:
            g["wob"] = wob
    return S.loft(r, slot, seg, arc=arc or (0, 360), thick=thick, angle=60)


def belt(bt, z, slot, h=0.034, grow=0.026, tilt=(0, 0, 0), seg=20, thick=0.008):
    g = ring(bt, z, grow)
    b = g["bone"]
    return S.loft([dict(c=(0, 0.002, z - h / 2), r=g["r"], rot=tilt, bone=b), dict(c=(0, 0.002, z + h / 2), r=g["r"], rot=tilt, bone=b)], slot, seg, thick=thick)


def collar(slot, h=0.085, r=(0.070, 0.062), flare=0.022, gap=70, z=None, inner=None, tilt=8, thick=0.006, lean=0.012):
    """ปกตั้ง เปิดหน้า gap องศา"""
    z = P["chest"][2] + 0.172 if z is None else z
    a = (270 + gap / 2 - 360, 270 - gap / 2)
    ch = S.loft([dict(c=(0, 0.006, z), r=r, rot=(-tilt, 0, 0)), dict(c=(0, 0.008 + lean * 0.5, z + h * 0.5), r=(r[0] + flare * 0.4, r[1] + flare * 0.4), rot=(-tilt, 0, 0)), dict(c=(0, 0.010 + lean, z + h), r=(r[0] + flare, r[1] + flare), rot=(-tilt, 0, 0))], slot, 16, arc=a, thick=thick, angle=60)
    if inner is not None:
        n = len(ch.f)
        k = 2 * 16
        ch.fslot = [slot] * k + [inner] * k + [slot] * (n - 2 * k)
    ch.w = {"chest": np.ones(len(ch.v), np.float32)}
    return ch


def on_limb(ch, bone, t=0.5, out=(1, 0, 0)):
    """ย้ายชิ้นที่ปั้นตั้งขึ้น (+Z) ไปติดบนท่อนกระดูก ที่สัดส่วน t  แกน +Z ชี้จากปลายกลับไปโคน และ -Y หันไปทาง out"""
    a, b = P[bone], T[bone]
    z = S.norm(a - b)
    o = np.asarray(out, float)
    y = -(o - z * float(o @ z))
    y = S.norm(y)
    x = np.cross(y, z)
    return ch.xform(np.stack([x, y, z], 1), a + (b - a) * t)


def cuff(bone, t0, t1, r0, r1, slot, thick=0.007, seg=12, dz=0.0):
    """ปลอกแขน/สนับแข้งรอบท่อนกระดูก  t0..t1 สัดส่วนบนท่อน  r0,r1 รัศมีหัว/ท้าย"""
    a, b = P[bone], T[bone]
    d = S.norm(b - a)
    return S.loft([dict(c=a + (b - a) * (t0 + (t1 - t0) * i / 2), r=r0 + (r1 - r0) * i / 2, dir=d, bone=bone) for i in range(3)], slot, seg, thick=thick, angle=60)


def plate(w, h, slot, edge=None, d=0.012, bulge=0.020, tip=0.35, notch=0.0):
    """แผ่นเกราะโค้ง ปลายแหลมล่าง ตั้งอยู่กลางจุดกำเนิด หันหน้า -Y  (ใช้กับ on_limb)"""
    o = [(-w, h * 0.5), (-w * 0.45, h * 0.5 + notch), (0, h * 0.5 + notch * 0.4), (w * 0.45, h * 0.5 + notch), (w, h * 0.5), (w * 0.92, -h * (0.5 - tip)), (0, -h * 0.5), (-w * 0.92, -h * (0.5 - tip))]
    ch = S.slab(o, d, slot, "xz", 0.004, edge=edge)
    ch.v[:, 1] += (ch.v[:, 0] / max(w, 1e-6)) ** 2 * bulge
    return ch


def scarf(m, slot, bt="a", tails=2, length=0.50, w=0.075):
    """ผ้าพันคอ ชายปลิวหลัง (กระดูก scarf1/scarf2)"""
    c = P["chest"][2]
    m.add(S.loft([dict(c=(0, 0.008, c + 0.168), r=(0.082, 0.076), rot=(-6, 0, 0)), dict(c=(0, 0.002, c + 0.196), r=(0.094, 0.090), rot=(-10, 4, 0)), dict(c=(0, 0.004, c + 0.224), r=(0.078, 0.074), rot=(-8, 0, 0))], slot, 16, thick=0.012, angle=70), bone="chest")
    for i in range(tails):
        x = (-0.030, 0.034, 0.0)[i]
        l = length * (1, 0.8, 0.65)[i]
        m.add(S.strand([(x, 0.080, c + 0.195), (x * 1.6, 0.120, c + 0.08), (x * 2.2, 0.150, c - 0.10), (x * 2.0, 0.175, c + 0.19 - l)], w * (1, 0.85, 0.7)[i], 0.010, slot, side=(1, 0, 0), n=9, bones=["chest", "scarf1", "scarf2"], taper=(0.7, 1, 1, 0.9, 0.35)), bone=None)
