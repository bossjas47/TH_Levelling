"""จอมยันต์ — เสื้อคลุมยาวสามชั้น ปีกไหล่แข็งปลายงอน แขนเสื้อทรงกรวยกว้าง มัดคัมภีร์ใบลานพาดเอวหลัง แถบกระดาษลายหมึกคิดเอง  มือขวาเหล็กจารยักษ์ มือซ้ายพัดใบลาน"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import A, BONES, HU, P, S, belt, body, boots, ring, sole, trouser, tw  # noqa: E402
from ranger import CZ, F, HP, SP, Tap, act, at, deg, flow, foot, hug, inlay, local, sheet, ss, stick, world, wrap, yoke  # noqa: E402,F401
import kit  # noqa: E402

PAL = {9: "#2b2836", 10: "#5a3b30", 11: "#2c2126", 12: "#cbbd9c", 14: "#efe6cf", 15: "#1d1a2a", 16: "#d9c08c", 17: "#2a2540", 18: "#a98450", 20: "#a9afc0", 21: "#c99a45", 22: "#1d1822", 23: "#e4e8f2"}

# ลายหมึกคิดเอง: เส้นละชุดจุดในกรอบ 0..1 (ขวา, ลง)
GLYPH = (
    ([(0.18, 0.10), (0.80, 0.06), (0.84, 0.42), (0.36, 0.50)], [(0.20, 0.74), (0.86, 0.70)], [(0.50, 0.30), (0.52, 0.98)]),
    ([(0.80, 0.04), (0.24, 0.24), (0.74, 0.46), (0.22, 0.68)], [(0.18, 0.92), (0.50, 0.82), (0.84, 0.96)]),
    ([(0.50, 0.02), (0.88, 0.28), (0.52, 0.56), (0.14, 0.30), (0.46, 0.04)], [(0.50, 0.30), (0.50, 0.98)], [(0.24, 0.82), (0.78, 0.82)]),
    ([(0.20, 0.06), (0.24, 0.62), (0.78, 0.60)], [(0.52, 0.10), (0.82, 0.30)], [(0.16, 0.94), (0.86, 0.86)]),
)


# ---------------------------------------------------------------- ชุด
def legw(th, z):
    """น้ำหนักชายเสื้อยาวถึงพื้น: หน้า-ข้างตามขา หลังตามกระดูกชายเสื้อ  ทุกชั้นใช้สูตรเดียวกัน ชั้นผ้าจึงไม่ทะลุกัน"""
    c, s = deg(th)
    c, s, z = np.broadcast_arrays(c, s, np.asarray(z, float))
    hw = 1 - ss(0.95, 0.74, z)
    bs = ss(0.10, 0.85, s) * 0.74
    u, kn, L = ss(0.80, 0.60, z), ss(0.60, 0.40, z), ss(-0.32, 0.32, c)
    r, g = 1 - hw, (1 - hw) * (1 - bs)
    W = {"hips": hw, "coat1": r * bs * (1 - u), "coat2": r * bs * u}
    for k, q in ((".L", L), (".R", 1 - L)):
        W["thigh" + k] = g * q * (1 - kn)
        W["shin" + k] = g * q * kn
    return {k: v.reshape(-1).astype(F) for k, v in W.items()}


def robe(bt, z0, z1, arc, ts, seg, grow, flare, hem=None, back=0.0, fold=0.0, nf=9):
    """ชั้นชายเสื้อคลุม -> (ตารางจุด, น้ำหนัก)  arc ครบ 360 = ปิดรอบ"""
    full = abs(arc[1] - arc[0]) >= 359.9
    th = arc[0] + (arc[1] - arc[0]) * np.arange(seg if full else seg + 1) / seg
    c, s = deg(th)
    h = np.array([hem(a) if hem else 0.0 for a in th])
    G, Z = [], []
    for t in ts:
        z = z0 + (z1 + h - z0) * t
        q = np.array([tw(bt, max(v, 0.86)) for v in z])
        g = grow + flare * t ** 1.1 + fold * t * np.cos(np.radians(th * nf))
        G.append(np.stack([c * (q[:, 0] + g), s * (q[:, 1] + g) + back * t * np.maximum(0, s) + 0.002, z], 1))
        Z.append(z)
    return np.stack(G), legw(np.broadcast_to(th, (len(ts), len(th))), np.stack(Z))


def strip(m, pts, w, wfn, glyphs, n=7, slot=14, side=(1, 0, 0), knot=7, ink=15, tail=0.045):
    """แถบกระดาษปลายหางแฉก เขียนลายหมึก  wfn(จุด, สัดส่วน) -> น้ำหนัก"""
    q = S.catmull(np.asarray(pts, F), n)
    s = S.norm(np.asarray(side, F))
    d = S.norm(np.gradient(q, axis=0))
    ww = np.full(n, w * 0.5)
    ww[0] *= 0.62
    G = np.stack([q - s * ww[:, None], q, q + s * ww[:, None]], 1)
    G[-1, 0] += d[-1] * tail
    G[-1, 2] += d[-1] * tail
    t = np.repeat(np.linspace(0, 1, n), 3)
    W = {k: np.asarray(v, F) for k, v in wfn(G.reshape(-1, 3), t).items()}
    nr = np.cross(d[0], s)
    ctr = q.mean(0) - (nr if nr[1] * q[0, 1] > 0 else -nr) * 0.5
    m.add(sheet(G, slot, 0.005, slot, 16, W=W, ctr=ctr))
    for r0, r1, g in glyphs:
        for st in GLYPH[g % len(GLYPH)]:
            k = max(4, len(st) + 1)
            m.add(inlay(G, W, [(0.22 + 1.56 * x, r0 + (r1 - r0) * y) for x, y in st], (w * 0.10, w * 0.17, w * 0.05), ink, 0.0035, k))
    if knot is not None:
        m.add(stick(S.bbox(q[0] + d[0] * 0.012, (w * 0.42, 0.011, 0.013), knot, 0.004), G, W))


def cape(m, bt):
    """ปีกไหล่แข็งสองชั้น มุมไหล่แหลมงอนขึ้น หลังทิ้งปลายแหลม"""
    k = 1.0 if bt == "a" else 0.955
    th = np.concatenate([np.linspace(-60, -14, 4), np.linspace(-7, 7, 3), np.linspace(18, 72, 4), np.linspace(81, 99, 3), np.linspace(108, 162, 4), np.linspace(173, 187, 3), np.linspace(194, 240, 4)])
    c, s = deg(th)
    tip = np.maximum(0, 1 - np.abs(np.abs(((th + 90) % 360) - 180) - 90) / 26.0) ** 1.4           # 1 ที่มุมไหล่
    vee = np.maximum(0, 1 - np.abs(th - 90) / 40.0)

    def layer(side, back, front, up, out, drop, slots, thick, lining, edge, wu):
        G = yoke(th, side, back, front, k, k)
        n = len(side)
        for i in range(n):
            t = i / (n - 1)
            G[i, :, 0] += np.sign(c) * tip * out * t ** 2.4 * k
            G[i, :, 1] *= 1 - 0.55 * tip * t
            G[i, :, 2] += tip * up * t ** 3 - vee * drop * t ** 2 + 0.010 * t * np.cos(np.radians(th * 8)) * (1 - tip)
        t = np.linspace(0, 1, n)[:, None]
        a = ss(0.50, 0.95, np.abs(c)) * ss(0.25, 0.85, t) * wu
        L = c > 0
        W = {"upperarm.L": a * L, "upperarm.R": a * ~L, "chest": 1 - a}
        W = {q: np.broadcast_to(v, (n, len(th))).reshape(-1).astype(F) for q, v in W.items()}
        m.add(sheet(G, slots[0], thick, lining, edge, W=W, fs=lambda i, j: slots[min(i, len(slots) - 1)], angle=38))
        return G, W
    low = layer([(0.120, 0.200), (0.190, 0.196), (0.250, 0.166), (0.292, 0.142), (0.318, 0.136), (0.330, 0.136)],
                [(0.100, 0.160), (0.146, 0.098), (0.178, 0.028), (0.198, -0.020), (0.212, -0.050), (0.217, -0.062)],
                [(0.098, 0.154), (0.140, 0.106), (0.162, 0.056), (0.172, 0.022), (0.178, 0.002), (0.180, -0.006)], 0.112, 0.066, 0.086, (6, 6, 6, 7, 21), 0.012, 8, 21, 0.42)
    layer([(0.076, 0.196), (0.128, 0.220), (0.186, 0.214), (0.226, 0.200), (0.238, 0.198)],
          [(0.074, 0.190), (0.118, 0.164), (0.150, 0.114), (0.170, 0.070), (0.175, 0.058)],
          [(0.072, 0.180), (0.108, 0.158), (0.140, 0.116), (0.157, 0.080), (0.161, 0.070)], 0.050, 0.030, 0.052, (5, 5, 5, 21), 0.010, 6, 21, 0.24)
    # คอตั้งบานหลัง
    ct = np.linspace(8, 172, 11)
    cc, cs = deg(ct)
    lift = 0.72 + 0.28 * np.sin(np.radians(ct))
    G = np.stack([np.stack([cc * rx, 0.010 + cs * ry, CZ + z * lift + 0.182 * (1 - lift)], 1) for rx, ry, z in ((0.080, 0.080, 0.176), (0.102, 0.108, 0.218), (0.128, 0.140, 0.262), (0.133, 0.146, 0.270))])
    m.add(sheet(G, 6, 0.008, 7, 21, W={"chest": np.ones(44, F)}, fs=lambda i, j: 21 if i == 2 else 6))
    # เม็ดปลายปีก เข็มกลัดหลัง โซ่หน้า
    for i in (0, 1):
        j = int(np.argmin(np.abs(th - (0, 180)[i])))
        q = low[0][-1, j]
        m.add(stick(S.lathe([(0.003, -0.052), (0.011, -0.030), (0.013, -0.018), (0.006, 0.0), (0.009, 0.008), (0.002, 0.016)], 21, 6, q + (0, 0, -0.006)), *low))
    y = low[0][2, list(th).index(90.0), 1]
    o = np.array([0, y + 0.010, CZ + 0.002])
    m.add(stick(S.lathe([(0.030, -0.010), (0.046, -0.004), (0.046, 0.006), (0.034, 0.012), (0.030, 0.008)], 21, 12, o, (0, 0.93, 0.36)), *low))
    m.add(stick(S.lathe([(0.020, 0.0), (0.020, 0.012), (0.006, 0.020)], 24, 8, o, (0, 0.93, 0.36)), *low))
    a, b = low[0][3, 0], low[0][3, -1]
    mid = (a + b) / 2 + (0, -0.050, -0.040)
    m.add(stick(S.pipe([a, mid, b], 0.006, 21, 5, 7), *low))
    m.add(stick(S.lathe([(0.004, -0.022), (0.018, -0.008), (0.018, 0.006), (0.006, 0.016)], 24, 7, mid + (0, -0.010, -0.012)), *low))
    return low


def bigsleeve(g):
    """แขนเสื้อทรงกรวย ปากหยดน้ำปลายแหลมห้อยทางด้านศอก (แขนยื่นหน้า = ห้อยลง)  มีซับใน"""
    u, f, h = P["upperarm.L"], P["forearm.L"], P["hand.L"]
    d1, d2 = S.norm(f - u), S.norm(h - f)
    rows = ((0.10, 0.058, 0.056, 0.058, 0), (0.28, 0.060, 0.058, 0.070, 0), (0.42, 0.064, 0.060, 0.092, 0), (0.54, 0.070, 0.062, 0.135, 0.004), (0.68, 0.082, 0.064, 0.205, 0.020), (0.82, 0.096, 0.067, 0.285, 0.055), (0.92, 0.106, 0.070, 0.340, 0.090), (1.01, 0.114, 0.073, 0.388, 0.124), (1.035, 0.116, 0.074, 0.400, 0.133))
    seg = 14
    ph = 2 * math.pi * np.arange(seg) / seg
    cp, sp = np.cos(ph), np.sin(ph)
    b = (1 + cp) / 2
    G, W = [], {"upperarm.L": [], "forearm.L": []}
    for t, w, yf, yb, ext in rows:
        v = float(ss(0.42, 0.58, t))
        c = u + (f - u) * (t * 2) if t <= 0.5 else f + (h - f) * (t * 2 - 1)
        d = S.norm(d1 * (1 - v) + d2 * v)
        ey = S.norm(np.array([0, 1.0, 0]) - d * d[1])
        e1 = np.cross(d, ey)
        k = float(np.interp(t, (0.4, 0.8, 1.0), (0, 0.45, 0.62)))
        gg = g if t < 0.5 else 1.0
        G.append(c + ey * ((yb - yf) / 2 + (yb + yf) / 2 * cp * gg)[:, None] + e1 * (w * gg * sp * (1 - k * b))[:, None] + d * (ext * b ** 1.6)[:, None] + np.array([-0.30, 0, -0.42]) * (ext * b ** 1.4)[:, None])
        W["upperarm.L"].append(np.full(seg, 1 - v))
        W["forearm.L"].append(np.full(seg, v))
    ctr = np.repeat(np.stack([g_.mean(0) for g_ in G]), seg, 0)
    return sheet(np.stack(G), 5, 0.008, 8, 21, closed=True, W={k: np.concatenate(v).astype(F) for k, v in W.items()}, ctr=ctr, fs=lambda i, j: 7 if i == 6 else (21 if i == 7 else (6 if i == 5 else 5)))


def bundle(m):
    """มัดคัมภีร์ใบลานพาดเอวหลัง"""
    R, o = S.rot_xyz((0, -9, 0)), np.array([0.0, 0.168, 1.030])

    def put(ch):
        m.add(ch.xform(R, o), bone="hips")
    put(S.bbox((0, 0, 0), (0.236, 0.030, 0.026), 16, 0.004))
    for z, sl in ((0.033, 10), (-0.033, 10)):
        put(S.bbox((0, 0, z), (0.250, 0.035, 0.0085), sl, 0.004))
    put(S.bbox((0, 0, 0.008), (0.240, 0.0315, 0.0035), 18))
    put(S.bbox((0, 0, -0.010), (0.240, 0.0315, 0.0030), 18))
    for x in (-0.150, 0.150):
        put(S.bbox((x, 0, 0), (0.012, 0.0385, 0.0455), 7, 0.004))
        put(S.bbox((x + 0.026, 0, 0), (0.005, 0.0375, 0.0445), 21, 0.002))
    for x in (-0.250, 0.250):
        put(S.bbox((x, 0, 0), (0.010, 0.0385, 0.0455), 21, 0.004))


def feet(m, bt):
    m.add(trouser([0.074, 0.060, 0.052], 0.30, 0.86, 9), mir=True)
    m.sculpt(boots(0.235, 10, 11, (0.056, 0.050)), tris=300, field=False)
    m.sculpt(boots(0.235, 10, 11, (0.056, 0.050), side=".R"), tris=300, field=False)
    m.add(wrap("shin.L", [(0.60, 0.044), (0.61, 0.0575), (0.70, 0.0565), (0.71, 0.044)], 21), mir=True)
    m.add(sole(11), bone="foot.L", mir=True)


def outfit(m, bt):
    tor = body(bt, 9, {"torso", "neck"}, voxel=0.0125)
    m.field.append(tor)
    g = 1.0 if bt == "a" else 0.92
    # เสื้อป้ายอก คอในซ้อนสองชั้น
    m.add(S.loft([ring(bt, z, q) for z, q in ((HP - 0.04, 0.020), (SP - 0.02, 0.018), (SP + 0.06, 0.018), (CZ + 0.02, 0.022), (CZ + 0.09, 0.024), (CZ + 0.145, 0.020))], 5, 18, angle=60))
    m.add(S.loft([dict(c=(0, 0.008, CZ + 0.150), r=(0.072, 0.066), bone="chest"), dict(c=(0, 0.011, CZ + 0.205), r=(0.0600, 0.0580), bone={"chest": 0.5, "neck": 0.5}), dict(c=(0, 0.013, CZ + 0.246), r=(0.0570, 0.0560), bone="neck")], 14, 14, thick=0.006, angle=60))
    v = np.linspace(0, 1, 9)
    for sg, gr in ((1, 0.030), (-1, 0.036)):                                                 # สาบเสื้อไขว้ (ซ้ายทับขวา)
        t0 = 270 + sg * (52 - 74 * v ** 1.1)
        z = CZ + 0.170 - 0.262 * v
        for w0, w1, sl, dg in ((-0.022, 0.026, 7, 0.0), (0.026, 0.033, 21, 0.001)):
            q = np.stack([hug(tor, t0 + sg * e / 0.13 * 40, z - e * 0.35, gr + dg) for e in (w0, w1)])
            m.add(sheet(q, sl, 0.006, W=tor.weights(q.reshape(-1, 3))))
    # ชายเสื้อสามชั้น + ผ้าหน้า
    ts = (0, 0.15, 0.32, 0.50, 0.68, 0.84, 0.925, 0.972, 1.0)
    G, W = robe(bt, HP + 0.03, 0.088, (0, 360), ts, 24, 0.010, 0.128, fold=0.010, nf=8)
    m.add(sheet(G, 17, 0.007, 9, 21, closed=True, W=W, fs=lambda i, j: 8 if i == 6 else (21 if i == 7 else 17)))
    G, W = robe(bt, HP + 0.04, 0.330, (-58, 238), ts, 20, 0.026, 0.158, hem=lambda a: -0.090 * max(0, math.sin(math.radians(a))) + 0.030 * abs(math.cos(math.radians(a))), back=0.030, fold=0.012)
    m.add(sheet(G, 5, 0.008, 8, 21, W=W, fs=lambda i, j: 7 if i == 6 else (21 if i == 7 else (6 if i == 5 else 5))))
    G, W = robe(bt, HP + 0.05, 0.690, (-70, 250), (0, 0.34, 0.66, 0.90, 1.0), 20, 0.042, 0.108, hem=lambda a: -0.085 * abs(math.cos(math.radians(a * 2.25 - 22.5))), back=0.020)
    m.add(sheet(G, 6, 0.008, 8, 21, W=W, fs=lambda i, j: 21 if i == 3 else 6))
    G, W = robe(bt, HP + 0.04, 0.270, (249, 291), ts, 2, 0.048, 0.150, hem=lambda a: -0.060 * (1 - abs(a - 270) / 21))
    m.add(sheet(G, 7, 0.007, 8, 21, W=W, fs=lambda i, j: 21 if i == 7 else (8 if i == 6 else 7)))
    for r0, r1, k in ((2.1, 3.4, 2), (3.7, 5.0, 1)):
        for st in GLYPH[k]:
            m.add(inlay(G, W, [(0.35 + 1.3 * x, r0 + (r1 - r0) * y) for x, y in st], (0.007, 0.012, 0.004), 21, 0.004, max(4, len(st) + 1)))
    # สายรัดเอวกว้าง
    bz = HP + 0.098
    m.add(belt(bt, bz, 7, 0.112, 0.036))
    for dz, sl, h_, gr in ((0.058, 21, 0.014, 0.041), (-0.058, 21, 0.014, 0.043), (0.0, 22, 0.030, 0.041)):
        m.add(belt(bt, bz + dz, sl, h_, gr))
    fy = -tw(bt, bz)[1] - 0.046
    m.add(S.lathe([(0.018, -0.006), (0.036, -0.004), (0.036, 0.005), (0.024, 0.010)], 21, 10, (0, fy, bz), (0, -1, 0)), bone="spine")
    m.add(S.lathe([(0.017, 0.0), (0.017, 0.013), (0.005, 0.018)], 24, 7, (0, fy, bz), (0, -1, 0)), bone="spine")
    low = cape(m, bt)
    bundle(m)
    m.add(bigsleeve(g), mir=True)
    # แขนใน มือ
    m.add(wrap("forearm.L", [(-0.10, 0.030), (0.0, 0.047 * g), (0.35, 0.045 * g), (0.36, 0.049 * g), (0.52, 0.045 * g), (0.53, 0.049 * g), (0.70, 0.043 * g), (0.71, 0.046 * g), (0.92, 0.040 * g), (0.98, 0.018)], 9, fs=lambda i, j: 9 if i < 2 else 12), mir=True)
    m.add(wrap("forearm.L", [(0.86, 0.030), (0.87, 0.0475 * g), (0.93, 0.0475 * g), (0.94, 0.030)], 9, fs=lambda i, j: 21), mir=True)
    m.sculpt(body(bt, 0, {"hands"}, voxel=0.0115, hand=1.04).add(S.ball(P["hand.L"], 0.027), 0.014, "hand.L", mir=True), tris=380, field=False)
    feet(m, bt)

    # แถบกระดาษ: หลังสองแถบยาวจากเข็มกลัด + ข้างเอวตามชายเสื้อ
    def back(V, t):
        a, b = ss(0.0, 0.10, t), ss(0.10, 0.38, t)
        return {"chest": 1 - a, "scarf1": a * (1 - b), "scarf2": a * b}
    y = float(low[0][2, :, 1].max())
    for x, l, w, gl in ((-0.046, 0.60, 0.070, ((0.9, 2.3, 0), (2.6, 4.0, 2), (4.3, 5.4, 1))), (0.050, 0.50, 0.062, ((0.9, 2.4, 3), (2.8, 4.2, 1), (4.5, 5.5, 0)))):
        m.add  # noqa: B018
        strip(m, [(x * 0.55, y + 0.012, CZ - 0.030), (x, y + 0.036, CZ - 0.03 - 0.30 * l), (x * 1.25, y + 0.052, CZ - 0.03 - 0.66 * l), (x * 1.45, y + 0.058, CZ - 0.03 - l)], w, back, gl)
    for a, l, w, gl in ((28, 0.50, 0.060, ((1.0, 2.4, 1), (2.9, 4.4, 3))), (152, 0.44, 0.060, ((1.0, 2.4, 2), (2.9, 4.4, 0))), (-40, 0.40, 0.052, ((1.0, 2.6, 3), (3.1, 4.8, 1))), (220, 0.46, 0.052, ((1.0, 2.6, 0), (3.1, 4.8, 2)))):
        c, s = deg(a)
        z = HP + 0.055 - np.linspace(0, l, 5)
        t = (HP + 0.05 - z) / (HP + 0.05 - 0.66)
        q = np.array([tw(bt, max(v, 0.86)) for v in z])
        e = 0.066 + 0.120 * np.maximum(0, t) ** 1.1
        p = np.stack([c * (q[:, 0] + e), s * (q[:, 1] + e) + 0.020 * np.minimum(1.4, t) * max(0, s), z], 1)
        strip(m, p, w, lambda V, t, a=a: legw(np.full(len(V), float(a)), V[:, 2]), gl, side=(-s, c, 0) if s > 0 else (s, -c, 0))


# ---------------------------------------------------------------- อาวุธ
def weapons(m):
    def put(ch, bone="grip.R", sd=".R"):
        m.add(HU.hold(ch, BONES, sd), bone=bone)
    # เหล็กจารยักษ์: ปลาย +Z
    put(S.lathe([(0.002, -0.318), (0.010, -0.300), (0.017, -0.276), (0.012, -0.252), (0.0075, -0.244), (0.0150, -0.232), (0.0150, -0.222), (0.0105, -0.214)], 21, 8))
    put(S.lathe([(0.0105, -0.216), (0.0125, -0.10), (0.0135, 0.0), (0.0140, 0.150)], 22, 8))
    for z in (-0.060, -0.034, -0.008, 0.018, 0.044):
        put(S.lathe([(0.0138, z - 0.009), (0.0168, z), (0.0142, z + 0.009)], 12, 8))
    put(S.lathe([(0.0140, 0.112), (0.0205, 0.120), (0.0205, 0.132), (0.0150, 0.142), (0.0175, 0.176), (0.0270, 0.196), (0.0270, 0.208), (0.0190, 0.222)], 21, 8))
    nib = [(0.0, 0.205), (0.030, 0.232), (0.034, 0.290), (0.026, 0.372), (0.015, 0.470), (0.008, 0.555), (-0.008, 0.555), (-0.015, 0.470), (-0.026, 0.372), (-0.034, 0.290), (-0.030, 0.232)]
    put(S.slab(nib, 0.026, 20, "yz", 0.011, edge=23))
    put(S.slab([(0.0, 0.545), (0.0095, 0.552), (0.0, 0.660), (-0.0095, 0.552)], 0.015, 24, "yz", 0.004))
    put(S.slab([(0.0035, 0.250), (0.0045, 0.330), (0.0022, 0.550), (-0.0022, 0.550), (-0.0045, 0.330), (-0.0035, 0.250)], 0.0295, 24, "yz", 0.001))
    for sg in (1, -1):                                                                     # เขี้ยวข้างปากจาร
        o = [(0.012, 0.200), (0.040, 0.214), (0.066, 0.250), (0.070, 0.300), (0.058, 0.350), (0.058, 0.296), (0.044, 0.256), (0.016, 0.236)]
        put(S.slab([(y * sg, z) for y, z in o], 0.013, 21, "yz", 0.004))
    for a, l in ((0, 0.150), (70, 0.120)):                                                  # พู่ท้ายด้าม
        p = [(0, 0, -0.300), (0.010, 0.018, -0.345), (0.014, 0.030, -0.300 - l * 0.8), (0.014, 0.032, -0.305 - l)]
        put(S.strand(p, 0.020, 0.010, 7, n=5, bone=None, taper=(0.5, 0.9, 1.0, 0.7)).xform(S.rot_xyz((0, 0, a))))
    # พัดใบลานร้อยเชือก
    f = lambda ch: put(ch, "prop.L", ".L")
    n = 9
    f(S.lathe([(0.010, -0.074), (0.016, -0.066), (0.0135, -0.020), (0.0150, 0.030), (0.020, 0.040), (0.012, 0.052)], 10, 8))
    for i in range(n):
        a = -62 + 124 * i / (n - 1)
        r0, r1 = 0.034, 0.352 - 0.020 * abs(i - 4) / 4
        w0, w1 = 0.011, 0.0245
        o = [(-w0, r0), (w0, r0), (w1, r1 - 0.030), (0.010, r1), (-0.010, r1), (-w1, r1 - 0.030)]
        R, t = S.rot_xyz((0, a, 0)) @ S.rot_xyz((0, 0, 9)), (0, 0.0026 * (i - 4), 0.012)
        f(S.slab(o, 0.0055, 10 if i in (0, 8) else (16, 18)[i % 2], "xz", edge=21 if i in (0, 8) else 18).xform(R, t))
        if i not in (0, 8):
            for sg in (1, -1):
                f(S.slab([(-0.0028, r0 + 0.075), (0.0028, r0 + 0.075), (0.0040, r1 - 0.052), (-0.0040, r1 - 0.052)], 0.0010, 17, "xz", center=(0, 0.0034 * sg, 0)).xform(R, t))
    for r, th in ((0.150, 0.0042), (0.286, 0.0046)):
        for sg in (1, -1):
            f(S.pipe([(math.sin(math.radians(a)) * r, 0.0085 * sg + 0.0026 * a / 15.5, 0.012 + math.cos(math.radians(a)) * r) for a in np.linspace(-64, 64, 9)], th, 7, 4, 9))
    f(S.lathe([(0.004, -0.012), (0.014, -0.006), (0.014, 0.006), (0.004, 0.012)], 24, 7, (0, 0, 0.030), (0, 1, 0)))
    for x, l in ((0.004, 0.150), (-0.006, 0.115)):
        f(S.strand([(x, 0, -0.070), (x * 2, 0.012, -0.110), (x * 3, 0.018, -0.075 - l * 0.8), (x * 3, 0.018, -0.075 - l)], 0.018, 0.009, 7, n=5, bone=None, taper=(0.5, 0.9, 1.0, 0.7)))


# ---------------------------------------------------------------- ท่า
def ready():
    """ท่าเตรียม: เหล็กจารลดต่ำทางขวา พัดตั้งข้างไหล่ซ้าย"""
    c = {**A.DEFAULT, **dict(hip=(0.0, -0.01, -0.055), hrot=(16, 3, 0), chest=(8, 2, 0), head=(-22, -4, 0)), **foot("l", -0.12, 0.13, 14), **foot("r", 0.14, -0.15, -34)}
    return local(c, dict(RH=(0.42, 0.10, 0.98), RW=(0.72, 0.42, -0.55), RA=(0.30, 0.50, 0.75), RE=(0.55, -0.75, -0.35), LH=(-0.35, 0.27, 1.20), LW=(-0.30, 0.10, 0.95), LA=(-0.10, 0.99, -0.05), LE=(-0.65, -0.35, -0.70)))


G0 = ready()


def clips(h):
    def idle(p):
        s, c = math.sin(2 * math.pi * p), math.cos(2 * math.pi * p)
        d = dict(G0)
        d["hip"] = (0.005 * c, -0.01, -0.055 - 0.009 * (0.5 + 0.5 * s))
        d["chest"] = (8 + 1.4 * c, 2 - 2.0 * s, 0)
        d["head"] = (-22 - 1.4 * c, -4 + 1.5 * s, 0)
        for k, a in (("lh", 0.016), ("rh", 0.010)):
            v = G0[k]
            d[k] = (v[0], v[1], v[2] + a * math.sin(2 * math.pi * p - 0.8))
        return d
    flow(h, "cidle", 1.7, idle, True)
    HU.stride(h, "crun", 0.56, G0)
    for n in ("a1", "a2", "a3", "a4", "s1", "s2", "s3", "s4", "ult"):
        act(h, n, [at(0, base=G0), at(4, RH=(0.10, 0.62, 1.30), RW=(0, 0.9, 0.3), LH=(-0.20, 0.55, 1.30)), at(10, base=G0)])


META = {"trail": {"R": [0.25, 0.66]}, "act": {n: dict(hits=[0.1]) for n in ("a1", "a2", "a3", "a4", "s1", "s2", "s3", "s4", "ult")}}
if __name__ == "__main__":
    kit.build("mystic", PAL, outfit, weapons, clips, META)
