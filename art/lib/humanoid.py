"""โครงกระดูกมนุษย์มาตรฐาน + ท่าพื้นฐานที่ใช้ซ้ำได้กับผู้เล่นและมอนสเตอร์ทรงคน"""
import math

import numpy as np

import anim as A
import model as M
import sculpt as S


def human_bones(H=1.72, shoulder=0.155, hip=0.085, arm=1.0, leg=1.0, neck=1.0, extra=True):
    """พิกัดออกแบบที่ความสูง 1.72 ม. แล้วคูณสเกล  arm/leg/shoulder ใช้ทำหุ่นล่ำ แขนยาว ขาสั้น
    คืน dict ชื่อ -> (พ่อ, หัว, หาง)"""
    k = H / 1.72
    lz = 0.90 * leg
    up = lz - 0.90
    z = lambda v: v + up
    B = {
        "root": (None, (0, 0, 0), (0, 0.12, 0)),
        "hips": ("root", (0, 0, z(0.93)), (0, 0, z(1.03))),
        "spine": ("hips", (0, 0, z(1.03)), (0, 0, z(1.18))),
        "chest": ("spine", (0, 0, z(1.18)), (0, 0, z(1.37))),
        "neck": ("chest", (0, 0.005, z(1.385)), (0, 0, z(1.385 + 0.07 * neck))),
        "head": ("neck", (0, 0, z(1.385 + 0.07 * neck)), (0, 0, z(1.385 + 0.07 * neck + 0.25))),
    }
    a1, a2, a3 = 0.25 * arm, 0.235 * arm, 0.09
    d = np.array([0.7071, 0, -0.7071])
    for s, x in ((".L", 1), (".R", -1)):
        m = np.array([x, 1, 1.0])
        p0 = np.array([shoulder, 0.0, z(1.345)])
        p1 = p0 + d * a1
        p2 = p1 + np.array([0.7, -0.06, -0.71]) * a2
        p3 = p2 + np.array([0.7, -0.06, -0.71]) * a3
        g = p2 + np.array([0.7, -0.06, -0.71]) * 0.055
        B["shoulder" + s] = ("chest", (0.03 * x, 0, z(1.345)), tuple(np.array([shoulder * 0.93, 0, z(1.347)]) * m))
        B["upperarm" + s] = ("shoulder" + s, tuple(p0 * m), tuple(p1 * m))
        B["forearm" + s] = ("upperarm" + s, tuple(p1 * m), tuple(p2 * m))
        B["hand" + s] = ("forearm" + s, tuple(p2 * m), tuple(p3 * m))
        B["grip" + s] = ("hand" + s, tuple(g * m), tuple((g + np.array([0, -0.12, 0])) * m))
        B["thigh" + s] = ("hips", (hip * x, 0, lz), (0.092 * x, -0.006, 0.49 * leg))
        B["shin" + s] = ("thigh" + s, (0.092 * x, -0.006, 0.49 * leg), (0.095 * x, 0.012, 0.085))
        B["foot" + s] = ("shin" + s, (0.095 * x, 0.012, 0.085), (0.10 * x, -0.13, 0.02))
    if extra:
        B["hair1"] = ("head", (0, 0.09, z(1.56)), (0, 0.13, z(1.40)))
        B["hair2"] = ("hair1", (0, 0.13, z(1.40)), (0, 0.14, z(1.18)))
        B["coat1"] = ("hips", (0, 0.10, z(0.96)), (0, 0.14, z(0.70)))
        B["coat2"] = ("coat1", (0, 0.14, z(0.70)), (0, 0.17, z(0.42)))
    return {n: (p, tuple(float(v) * k for v in h), tuple(float(v) * k for v in t)) for n, (p, h, t) in B.items()}


def grip_frame(bones, side=".R"):
    """กรอบอ้างอิงที่มือจับอาวุธ: ปั้นอาวุธให้ด้ามอยู่ที่จุดกำเนิด ใบชี้ +Z คมหัน -Y แล้วใช้ hold() ย้ายไปที่มือ"""
    g = np.array(bones["grip" + side][1], float)
    d = A._n(np.array(bones["grip" + side][2], float) - g)
    h = A._n(np.array(bones["hand" + side][2], float) - np.array(bones["hand" + side][1], float))
    e = A._n(h - d * float(h @ d))
    return np.stack([np.cross(-e, d), -e, d], 1), g


def hold(ch, bones, side=".R"):
    """ย้ายชิ้นอาวุธ (ปั้นตั้งขึ้นตาม +Z) ไปอยู่ในมือ  ใช้คู่กับ m.add(..., bone="grip.R")"""
    R, t = grip_frame(bones, side)
    return ch.xform(R, t)


def tail_bones(parent, pts, name="tail"):
    """กระดูกหาง/หนวด/ผ้า ต่อกันตามจุด pts -> dict เพิ่มเข้า BONES"""
    o = {}
    for i in range(len(pts) - 1):
        o[f"{name}{i + 1}"] = (parent if i == 0 else f"{name}{i}", tuple(map(float, pts[i])), tuple(map(float, pts[i + 1])))
    return o


def wave(names, p, yaw=8, pitch=5, lag=0.16, base=(0, 0), grow=0.75):
    """คลื่นไล่ตามกระดูกต่อเนื่อง -> dict fk แบบ '@ชื่อ' (หาง ชายผ้า ผม โซ่)"""
    o = {}
    for i, n in enumerate(names):
        a = 2 * math.pi * (p - i * lag)
        g = 0.5 + grow * i / max(1, len(names))
        o["@" + n] = (base[0] / len(names) + yaw * g * math.sin(a), base[1] / len(names) + pitch * g * math.sin(a + 1.1), 0)
    return o


# ---------------------------------------------------------------- เรือนร่างพื้นฐาน (ผิวเนียนต่อกันทั้งตัว)
def body_sculpt(bones, slot=0, voxel=0.011, muscle=1.0, slim=1.0, bust=0.0, waist=1.0, hipw=1.0, parts="all", hand=1.0, adapt=0.25):
    """ร่างกายคอลงไป  parts: 'all' หรือเซตของ {'torso','arms','hands','legs','feet','neck'}"""
    P = {"torso", "arms", "hands", "legs", "feet", "neck"} if parts == "all" else set(parts)
    h = {n: np.array(b[1]) for n, b in bones.items()}
    t = {n: np.array(b[2]) for n, b in bones.items()}
    k = (h["neck"][2]) / 1.385
    sw = h["upperarm.L"][0]
    s = S.Sculpt(slot, voxel=voxel, adapt=adapt)
    m = muscle * k
    if "neck" in P:
        s.add(S.cone(h["neck"] + (0, 0.012 * k, -0.03 * k), h["head"] + (0, 0.004 * k, 0.03 * k), 0.052 * m, 0.047 * m), 0.02 * k, "neck")
    if "torso" in P:
        c = h["chest"]
        s.add(S.ell(h["hips"] + (0, 0.004 * k, 0.005 * k), (0.135 * k * hipw, 0.098 * k, 0.095 * k)), 0.05 * k, "hips")
        s.add(S.ell((0, 0, h["spine"][2] + 0.07 * k), (0.108 * k * waist * slim, 0.080 * k * waist, 0.12 * k)), 0.06 * k, "spine")
        s.add(S.ell((0, 0.004 * k, c[2] + 0.075 * k), (max(sw * 0.98, 0.1 * k) * slim, 0.105 * m, 0.13 * k)), 0.07 * k, "chest")
        s.add(S.ell((0, 0.01 * k, c[2] + 0.155 * k), (sw * 0.80, 0.066 * m, 0.045 * k)), 0.05 * k, "chest")   # บ่า
        if bust > 0:
            s.add(S.ell((0.060 * k, -0.062 * k, c[2] + 0.055 * k), (0.056 * k * bust, 0.052 * k * bust, 0.054 * k * bust)), 0.03 * k, "chest", mir=True)
        elif muscle > 0.9:
            s.add(S.ell((0.062 * k, -0.058 * m, c[2] + 0.085 * k), (0.066 * m, 0.042 * m, 0.048 * k)), 0.022 * k, "chest", mir=True)
    if "arms" in P:
        u, f, w = h["upperarm.L"], h["forearm.L"], h["hand.L"]
        s.add(S.ball(u + (0.006 * k, 0, 0.004 * k), 0.054 * m * slim), 0.045 * k, "upperarm.L", mir=True)
        s.add(S.cone(u, f, 0.046 * m * slim, 0.036 * m * slim), 0.03 * k, "upperarm.L", mir=True)
        s.add(S.cone(f, f + (w - f) * 0.42, 0.036 * m * slim, 0.039 * m * slim), 0.015 * k, "forearm.L", mir=True)
        s.add(S.cone(f + (w - f) * 0.35, w, 0.039 * m * slim, 0.025 * k * slim), 0.02 * k, "forearm.L", mir=True)
    if "hands" in P:
        w, g = h["hand.L"], h["grip.L"]
        d = (t["hand.L"] - w) / np.linalg.norm(t["hand.L"] - w)
        s.add(S.ell(w + d * 0.045 * k * hand, (0.034 * k * hand, 0.038 * k * hand, 0.042 * k * hand), (0, 45, 0)), 0.018 * k, "hand.L", mir=True)
        # นิ้วกำรอบด้ามจับ + หัวแม่มือ
        s.add(S.ell(w + d * 0.072 * k * hand + (0.004 * k, -0.004 * k, 0), (0.026 * k * hand, 0.036 * k * hand, 0.026 * k * hand), (0, 45, 0)), 0.012 * k, "hand.L", mir=True)
        s.add(S.cone(w + d * 0.03 * k + (0, -0.026 * k, 0), w + d * 0.062 * k * hand + (-0.012 * k, -0.045 * k, 0.004 * k), 0.013 * k * hand, 0.011 * k * hand), 0.01 * k, "hand.L", mir=True)
    if "legs" in P:
        th, sh, ft = h["thigh.L"], h["shin.L"], h["foot.L"]
        s.add(S.cone(th + (0.004 * k, 0, 0.0), sh, 0.080 * m * slim, 0.050 * m * slim), 0.045 * k, "thigh.L", mir=True)
        s.add(S.ell(th + (0.006 * k, 0.045 * k, -0.012 * k), (0.070 * k * hipw, 0.062 * k, 0.075 * k)), 0.04 * k, "thigh.L", mir=True)
        s.add(S.cone(sh, sh + (ft - sh) * 0.34 + (0, 0.014 * k, 0), 0.049 * m * slim, 0.050 * m * slim), 0.02 * k, "shin.L", mir=True)
        s.add(S.cone(sh + (ft - sh) * 0.30 + (0, 0.012 * k, 0), ft, 0.049 * m * slim, 0.031 * k * slim), 0.02 * k, "shin.L", mir=True)
    if "feet" in P:
        ft = h["foot.L"]
        s.add(S.ell(ft + (0.002 * k, 0.018 * k, -0.045 * k), (0.032 * k, 0.040 * k, 0.040 * k)), 0.02 * k, "foot.L", mir=True)
        s.add(S.ell(ft + (0.006 * k, -0.075 * k, -0.055 * k), (0.041 * k, 0.095 * k, 0.030 * k)), 0.03 * k, "foot.L", mir=True)
        s.cut(S.halfspace((0, 0, 0.0), (0, 0, 1), 3.0), 0.004)
    return s


# ---------------------------------------------------------------- ท่าพื้นฐาน
STAND = dict(hip=(0, 0, -0.015), hrot=(0, 0, 0), chest=(0, 2, 0), head=(0, -2, 0),
             rh=(0.25, 0.04, -0.49), lh=(-0.25, 0.04, -0.49), re=(0.6, -0.7, -0.3), le=(-0.6, -0.7, -0.3),
             rf=(0.105, -0.02, 0.085), lf=(-0.105, 0.03, 0.085), rfr=(-12, 0), lfr=(12, 0), rw=None, lw=None)
GUARD = dict(hip=(0, 0, -0.085), hrot=(22, 6, 0), chest=(8, 6, 0), head=(-26, -8, 0),
             rh=(0.17, 0.27, -0.22), rw=(-0.2, 0.75, 0.6), lh=(-0.20, 0.24, -0.26),
             re=(0.7, -0.3, -0.6), le=(-0.7, -0.3, -0.6),
             rf=(0.17, -0.17, 0.085), lf=(-0.13, 0.18, 0.085), rfr=(-28, 0), lfr=(6, 0))


def breathe(h, name, base, dur=2.0, amp=1.0, sway=0.0, fk=None):
    """ยืนหายใจ  fk(p) -> dict หมุนกระดูกเสริม (ดู wave)"""
    b = A.merge(A.DEFAULT, base)

    def fn(p):
        s, c = math.sin(2 * math.pi * p), math.cos(2 * math.pi * p)
        d = dict(b)
        hx = b["hip"]
        d["hip"] = (hx[0] + 0.006 * sway * c, hx[1], hx[2] - 0.009 * amp * (0.5 + 0.5 * s))
        ch = b["chest"]
        d["chest"] = (ch[0] + 1.2 * sway * c, ch[1] - 1.8 * amp * s, ch[2])
        hd = b["head"]
        d["head"] = (hd[0], hd[1] + 1.2 * amp * s, hd[2])
        for k in ("rh", "lh"):
            v = b[k]
            d[k] = (v[0], v[1], v[2] + 0.010 * amp * math.sin(2 * math.pi * p - 0.7))
        if fk:
            d["fk"] = fk(p)
        return d

    return h.func(name, dur, fn)


def stride(h, name, dur, base, step=0.36, lift=0.26, lean=14, bounce=0.035, sink=0.07, armswing=0.24, twist=16, hold=None, width=0.07, headup=None, fk=None):
    """วิ่ง/เดิน  hold: เซตของช่อง ('rh','lh') ที่ไม่ต้องแกว่ง (ถืออาวุธค้าง)"""
    b = A.merge(A.DEFAULT, base)
    hold = hold or ()

    def foot(q):
        s = -math.sin(q)  # เท้าลอยตอนเหวี่ยงจากหลังมาหน้า ติดพื้นตอนถอยจากหน้าไปหลัง
        return step * math.cos(q), 0.085 + max(0, s) * lift, (max(0, s) * 58 - 8 * max(0, math.cos(q)) - 6)

    def fn(p):
        a = 2 * math.pi * p
        c = math.cos(a)
        f1, u1, p1 = foot(a)
        f2, u2, p2 = foot(a + math.pi)
        d = dict(b)
        hx = b["hip"]
        d["hip"] = (hx[0], hx[1] + 0.03, hx[2] - sink + bounce * 2 * abs(math.sin(a)) * 0.5)
        d["hrot"] = (b["hrot"][0] * 0.3 + twist * 0.5 * c, lean, -3.0 * math.sin(a))
        ch = b["chest"]
        d["chest"] = (ch[0] * 0.3 - twist * c, ch[1] * 0.3 + lean * 0.5, 0)
        d["head"] = (twist * 0.5 * c, -(lean * 1.25) if headup is None else headup, 0)
        d["rf"], d["lf"] = (width, f1, u1), (-width, f2, u2)
        d["rfr"], d["lfr"] = (-3, p1), (3, p2)
        if "rh" not in hold:
            d["rh"] = (0.23, -0.04 - armswing * c, -0.31 + 0.11 * max(0, -c))
            d["re"] = (0.35, -1, -0.15)
        if "lh" not in hold:
            d["lh"] = (-0.23, -0.04 + armswing * c, -0.31 + 0.11 * max(0, c))
            d["le"] = (-0.35, -1, -0.15)
        if fk:
            d["fk"] = fk(p)
        return d

    return h.func(name, dur, fn)


def hit_react(h, name, base, dur=0.4):
    b = A.merge(A.DEFAULT, base)
    k = A.merge(b, hip=(0.0, -0.09, b["hip"][2] - 0.05), hrot=(b["hrot"][0] - 14, -14, 0), chest=(b["chest"][0] - 16, -16, 6), head=(18, 14, -8),
                rh=(0.34, 0.08, -0.30), lh=(-0.34, 0.12, -0.24))
    return h.clip(name, [A.K(0, base=b), A.K(0.07, "out", base=k), A.K(dur, "io", base=b)])


def fall_back(h, name, base, dur=1.0):
    """ล้มหงาย"""
    b = A.merge(A.DEFAULT, base)
    k1 = A.merge(b, hip=(0, -0.10, -0.12), hrot=(0, -18, 0), chest=(0, -20, 0), head=(0, 22, 0), rh=(0.42, 0.10, -0.05), lh=(-0.42, 0.12, -0.02), rw=None, lw=None)
    k2 = A.merge(k1, hip=(0, -0.42, -0.70), hrot=(0, -72, 4), chest=(0, -6, 0), head=(0, 8, 10), rh=(0.45, 0.02, 0.10), lh=(-0.45, 0.05, 0.05),
                 rf=(0.16, 0.10, 0.10), lf=(-0.16, 0.22, 0.12), rfr=(-20, -45), lfr=(20, -40), rk=(0.4, 1, 0.8), lk=(-0.4, 1, 0.8))
    k3 = A.merge(k2, hip=(0, -0.44, -0.83), hrot=(0, -86, 3), head=(0, 2, 16), rf=(0.18, 0.36, 0.07), lf=(-0.16, 0.42, 0.06), rh=(0.46, -0.02, 0.0), lh=(-0.46, -0.02, -0.05))
    return h.clip(name, [A.K(0, base=b), A.K(dur * 0.25, "out", base=k1), A.K(dur * 0.55, "in", base=k2), A.K(dur * 0.7, "out", base=k3), A.K(dur, "lin", base=k3)])


def rise(h, name, base, dur=0.9):
    """ผุดขึ้นจากพื้น (ใช้ตอนเกิด)"""
    b = A.merge(A.DEFAULT, base)
    k0 = A.merge(b, hip=(0, 0, -0.62), hrot=(0, 52, 0), chest=(0, 40, 0), head=(0, 34, 0), rh=(0.16, 0.34, -0.36), lh=(-0.16, 0.34, -0.36), rf=(0.14, -0.06, 0.085), lf=(-0.14, 0.02, 0.085), rk=(0.5, 1, 0), lk=(-0.5, 1, 0))
    k1 = A.merge(b, hip=(0, 0, -0.02), hrot=(0, -8, 0), chest=(0, -14, 0), head=(0, -10, 0), rh=(0.40, 0.0, -0.28), lh=(-0.40, 0.0, -0.28))
    return h.clip(name, [A.K(0, base=k0), A.K(dur * 0.55, "io", base=k1), A.K(dur, "io", base=b)])
