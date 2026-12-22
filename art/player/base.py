"""ผู้เล่น: หัว หน้า ผม เครื่องประดับ ชุดลำลอง และท่าทางส่วนกลาง -> public/models/player_base.glb"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import head as HD  # noqa: E402
from rig import A, BASE_PAL, BONES, HU, K, M, P, S, T, body, boots, limb, model, pelvis, ring, sleeve, sole, trouser  # noqa: E402,F401

NAME = "player_base"
KK = A.K


# ---------------------------------------------------------------- ชุดลำลอง: ฮู้ดแขนยาวกับกางเกงผ้า
def casual(bt):
    m = model(f"outfit_casual_{bt}")
    m.sculpt(body(bt, 0, {"hands", "neck"}), tris=520)
    c = P["chest"][2]
    m.add(S.loft([ring(bt, P["hips"][2] - 0.035, 0.024), ring(bt, P["hips"][2] + 0.02, 0.030), ring(bt, P["spine"][2] + 0.03, 0.030), ring(bt, c + 0.02, 0.026), ring(bt, c + 0.09, 0.020), ring(bt, c + 0.145, 0.016),
                  dict(c=(0, 0.006, c + 0.190), r=(0.064, 0.056), bone="chest")], 5, 20, thick=0.008, angle=60))
    m.add(S.loft([ring(bt, P["hips"][2] - 0.045, 0.022), ring(bt, P["hips"][2] - 0.010, 0.026)], 6, 20, thick=0.010))
    m.add(sleeve([0.066, 0.056, 0.052, 0.040], 0.0, 0.93, 5), mir=True)
    m.add(sleeve([0.041, 0.040], 0.90, 0.99, 6, thick=0.008), mir=True)
    sh = S.Sculpt(5, voxel=0.0125, adapt=0.35)
    sh.add(S.ell(P["upperarm.L"] + (-0.006, 0, 0.002), (0.066, 0.064, 0.060)), 0.03, {"a": "upperarm.L"}["a"], mir=True)
    m.sculpt(sh, tris=260, field=False)
    hood = S.Sculpt(6, voxel=0.0125, adapt=0.35)
    hood.add(S.torus((0, 0.034, c + 0.180), 0.086, 0.034, (22, 0, 0)), 0.02, "chest").add(S.ell((0, 0.100, c + 0.130), (0.080, 0.050, 0.070)), 0.05, "chest")
    hood.cut(S.ell((0, 0.010, c + 0.215), (0.066, 0.064, 0.060)), 0.02)
    m.sculpt(hood, tris=420, field=False)
    for s in (-1, 1):
        m.add(S.pipe([(0.026 * s, -0.082, c + 0.150), (0.030 * s, -0.112, c + 0.080), (0.028 * s, -0.114, c + 0.030)], 0.0042, 14, 5), bone="chest")
    m.add(S.slab([(-0.070, 0.045), (0.070, 0.045), (0.088, -0.045), (-0.088, -0.045)], 0.012, 6, "xz", 0.004, (0, -(0.092 if bt == "a" else 0.080) - 0.030, P["spine"][2] - 0.005)), bone="spine")
    m.add(pelvis(bt, 9, 0.012))
    m.add(trouser([0.094, 0.078, 0.062, 0.058], 0.0, 0.93, 9, thick=0.0), mir=True)
    m.sculpt(boots(0.135, 14, 15, (0.050, 0.046)), tris=360, field=False)
    m.sculpt(boots(0.135, 14, 15, (0.050, 0.046), side=".R"), tris=360, field=False)
    m.add(sole(15), bone="foot.L", mir=True)
    return m


# ---------------------------------------------------------------- ท่าทางส่วนกลาง
def clips(rig):
    h = A.Humanoid(rig)
    ST = A.merge(A.DEFAULT, HU.STAND)
    CH = lambda a=3, b=4: (lambda p: {"@coat1": (0, a * math.sin(2 * math.pi * p), 0), "@coat2": (0, b * math.sin(2 * math.pi * p - 1), 0), "@scarf1": (3 * math.sin(2 * math.pi * p), 4, 0), "@scarf2": (5 * math.sin(2 * math.pi * p - 1), 5, 0)})
    HU.breathe(h, "idle", ST, 2.4, fk=CH())
    HU.stride(h, "walk", 0.96, ST, step=0.26, lift=0.10, lean=3, bounce=0.018, sink=0.02, armswing=0.15, twist=8)
    HU.stride(h, "run", 0.60, ST, step=0.44, lift=0.30, lean=15, bounce=0.045, sink=0.075, armswing=0.26, twist=17)
    HU.hit_react(h, "hit", HU.GUARD, 0.36)
    # ม้วนหน้า
    tuck = dict(chest=(0, 38, 0), head=(0, 34, 0), rh=(0.16, 0.30, -0.36), lh=(-0.16, 0.30, -0.36), re=(1, -0.2, 0), le=(-1, -0.2, 0), rw=None, lw=None)

    def roll(p):
        q = 1 - (1 - p) ** 1.55
        ang = 360 * min(1.0, max(0.0, (q - 0.08) / 0.80))
        tk = math.sin(math.pi * min(1, max(0, p / 0.92))) ** 0.6
        a = math.radians(ang)
        z = -0.42 * tk - 0.05
        rad = 0.30 * tk
        d = A.merge(A.DEFAULT, HU.GUARD)
        d["hip"] = (0, 0.02 - rad * math.sin(a) * 0.6, z - rad * (1 - math.cos(a)) * 0.10)
        d["hrot"] = (0, ang + 24 * tk, 0)
        for k, v in tuck.items():
            g = d.get(k)
            d[k] = v if v is None or g is None else tuple(np.asarray(g, float) * (1 - tk) + np.asarray(v, float) * tk)
        # เท้าหมุนตามตัว
        hipz = 0.93 * K + d["hip"][2]
        for k, x in (("rf", 0.09), ("lf", -0.09)):
            l = np.array([0.0, -0.50 + 0.16 * tk])           # หน้า, บน เทียบสะโพก
            l = np.array([0.24 * tk, -(0.84 - 0.44 * tk)])
            f = l[0] * math.cos(a) - l[1] * -math.sin(a) * -1
            u = l[1] * math.cos(a) - l[0] * math.sin(a)
            f = l[0] * math.cos(a) + l[1] * -math.sin(a) * -1 * -1
            d[k] = (x, d["hip"][1] + f, max(0.06, hipz + u))
        d["rfr"], d["lfr"] = (0, ang % 360 if tk > 0.02 else 0), (0, ang % 360 if tk > 0.02 else 0)
        d["rk"], d["lk"] = (0.2, 1, 0), (-0.2, 1, 0)
        return d
    h.func("roll", 0.56, roll, loop=False)
    # กระเด็นล้ม -> ลุก
    HU.fall_back(h, "knock", HU.GUARD, 0.75)
    lie = A.merge(A.DEFAULT, hip=(0, -0.44, -0.83), hrot=(0, -86, 3), chest=(0, -6, 0), head=(0, 2, 16), rh=(0.46, -0.02, 0.0), lh=(-0.46, -0.02, -0.05), rf=(0.18, 0.36, 0.07), lf=(-0.16, 0.42, 0.06), rfr=(-20, -45), lfr=(20, -40), rk=(0.4, 1, 0.8), lk=(-0.4, 1, 0.8))
    h.clip("getup", [KK(0, base=lie), KK(0.24, "io", hip=(0, -0.24, -0.62), hrot=(0, -20, 0), chest=(0, 34, 0), head=(0, 10, 0), rh=(0.30, -0.10, -0.52), lh=(-0.10, 0.30, -0.30), rf=(0.16, 0.12, 0.085), lf=(-0.14, 0.02, 0.085), rfr=(-10, 0), lfr=(10, 10)),
                     KK(0.46, "io", hip=(0, -0.04, -0.34), hrot=(0, 34, 0), chest=(0, 22, 0), head=(0, -30, 0), rk=(0.2, 1, 0), lk=(-0.2, 1, 0), lh=(-0.16, 0.34, -0.44)), KK(0.72, "out", base=A.merge(A.DEFAULT, HU.GUARD))])
    # ล้มรอเพื่อนช่วย (คุกเข่ากุมอก)
    def down(p):
        s = math.sin(2 * math.pi * p)
        return A.merge(A.DEFAULT, hip=(0.0, 0.0, -0.50 - 0.012 * s), hrot=(8, 26, 0), chest=(4, 34 + 3 * s, 0), head=(0, 26 + 3 * s, 4), rh=(0.02, 0.26, -0.26), re=(1, -0.2, -0.4), lh=(-0.24, 0.30, -0.60), lw=None,
                       rf=(0.12, -0.42, 0.10), rfr=(-4, 62), rk=(0.1, 1, -0.4), lf=(-0.14, 0.16, 0.085), lfr=(8, 0), lk=(-0.2, 1, 0.1))
    h.func("down", 2.0, down)
    kneel = A.merge(A.DEFAULT, hip=(0, 0, -0.46), hrot=(0, 20, 0), chest=(0, 22, 0), head=(0, 10, 0), rh=(0.10, 0.46, -0.32), lh=(-0.10, 0.46, -0.32), rf=(0.12, -0.38, 0.10), rfr=(-4, 60), rk=(0.1, 1, -0.4), lf=(-0.14, 0.18, 0.085), lk=(-0.2, 1, 0.1))
    h.func("revive", 1.2, lambda p: A.merge(kneel, rh=(0.10, 0.46, -0.32 + 0.035 * math.sin(2 * math.pi * p)), lh=(-0.10, 0.46, -0.32 + 0.035 * math.sin(2 * math.pi * p))))
    # ฉลุเงา: ยื่นมือจับเงา -> ดึงเส้นด้ายขึ้น -> กรีดตวัดเปิดลาย
    h.clip("carve", [KK(0, base=ST), KK(0.35, "out", hip=(0, 0.03, -0.10), hrot=(-10, 8, 0), chest=(-14, 10, 0), head=(10, 4, 0), rh=(0.10, 0.52, -0.40), re=(0.7, -0.4, -0.6), lh=(-0.26, 0.02, -0.42), lf=(-0.12, 0.20, 0.085), rf=(0.13, -0.12, 0.085)),
                     KK(0.95, "io", hip=(0, -0.02, -0.06), hrot=(6, -2, 0), chest=(8, -6, 0), head=(-4, -8, 0), rh=(0.16, 0.44, 0.10)), KK(1.35, "io", rh=(0.20, 0.36, 0.30), chest=(12, -10, 0), head=(-8, -16, 0)),
                     KK(1.50, "out", rh=(0.42, -0.06, 0.38), chest=(-24, -8, 0), hrot=(-14, -2, 0), head=(18, -6, 0)), KK(1.64, "snap", hip=(0, 0.10, -0.12), hrot=(20, 10, 0), chest=(30, 14, 0), head=(-30, -4, 0), rh=(-0.26, 0.50, -0.20), lh=(-0.34, -0.10, -0.30)),
                     KK(2.05, "out", rh=(-0.30, 0.44, -0.24)), KK(2.40, "io", base=ST)])
    h.clip("summon", [KK(0, base=ST), KK(0.22, "out", hip=(0, 0, -0.10), chest=(-12, 14, 0), head=(6, 6, 0), rh=(0.18, 0.34, -0.46), lh=(-0.18, 0.34, -0.46)), KK(0.46, "back", hip=(0, 0, 0.0), chest=(0, -14, 0), head=(0, -8, 0), rh=(0.42, 0.20, 0.26), lh=(-0.42, 0.20, 0.26)), KK(0.95, "io", base=ST)])
    h.clip("command", [KK(0, base=ST), KK(0.14, "out", chest=(-22, -4, 0), rh=(0.24, 0.02, 0.10)), KK(0.26, "snap", hip=(0, 0.05, -0.05), hrot=(10, 4, 0), chest=(22, 6, 0), head=(-22, -4, 0), rh=(0.10, 0.60, 0.04), re=(0.8, 0, -0.6), lf=(-0.11, -0.14, 0.085), rf=(0.11, 0.16, 0.085)), KK(0.62, "lin", rh=(0.10, 0.60, 0.04)), KK(0.9, "io", base=ST)])
    h.clip("drink", [KK(0, base=ST), KK(0.22, "io", rh=(0.06, 0.24, 0.10), re=(1, 0, -0.5), head=(0, -6, 0)), KK(0.42, "io", rh=(0.03, 0.20, 0.20), head=(0, -26, 0), chest=(0, -10, 0)), KK(0.72, "lin", rh=(0.03, 0.20, 0.21)), KK(1.0, "io", base=ST)])
    air = A.merge(ST, hip=(0, 0, 0), hrot=(0, 4, 0), chest=(0, 6, 0), rh=(0.36, 0.05, -0.14), lh=(-0.36, 0.12, -0.10), rf=(0.10, 0.12, 0.34), lf=(-0.10, -0.18, 0.20), rfr=(0, 30), lfr=(0, 55))
    h.func("air", 0.8, lambda p: A.merge(air, rh=(0.36, 0.05, -0.14 + 0.02 * math.sin(2 * math.pi * p))))
    # ---- อิโมต
    wai = A.merge(ST, chest=(0, 4, 0), head=(0, 4, 0), rh=(0.018, 0.22, -0.06), lh=(-0.018, 0.22, -0.06), re=(1, -0.2, -0.7), le=(-1, -0.2, -0.7), rf=(0.055, 0, 0.085), lf=(-0.055, 0, 0.085), rw=(0, 0.35, 1), lw=(0, 0.35, 1))
    h.clip("wai", [KK(0, base=ST), KK(0.45, "io", base=wai), KK(0.95, "io", hrot=(0, 16, 0), chest=(0, 20, 0), head=(0, 26, 0), rh=(0.018, 0.21, 0.06), lh=(-0.018, 0.21, 0.06)), KK(1.35, "lin", rh=(0.018, 0.21, 0.06)), KK(1.75, "io", base=wai), KK(2.15, "io", base=ST)])

    def dance(p):                                    # รำวง: จีบสลับตั้งวง ย่อตามจังหวะ
        a = 2 * math.pi * p
        s, c = math.sin(a), math.cos(a)
        b2 = abs(math.sin(2 * a))
        k = 0.5 + 0.5 * math.tanh(3 * s)
        hi, lo = np.array([0.42, 0.16, 0.16]), np.array([0.30, 0.34, -0.24])
        r = hi * k + lo * (1 - k)
        l = lo * k + hi * (1 - k)
        return A.merge(ST, hip=(0.05 * s, 0, -0.05 - 0.05 * b2), hrot=(10 * s, 0, -4 * s), chest=(-8 * s, 0, 7 * s), head=(8 * s, -2, 12 * s), rh=tuple(r), lh=(-l[0], l[1], l[2]), re=(1, -0.5, -0.4), le=(-1, -0.5, -0.4),
                       rw=(0.3, -0.5 + k, 0.9 - 1.6 * (1 - k)), lw=(-0.3, 0.5 - k, 0.9 - 1.6 * k), rf=(0.12, 0.04 * s, 0.085 + 0.09 * max(0, -s)), lf=(-0.12, -0.04 * s, 0.085 + 0.09 * max(0, s)), rfr=(-24, 0), lfr=(24, 0), fk=CH(4, 5)(p))
    h.func("dance", 3.2, dance)
    sit = A.merge(ST, hip=(0, -0.05, -0.76), hrot=(0, -6, 0), chest=(0, 12, 0), head=(0, -2, 0), rh=(0.22, 0.30, -0.44), lh=(-0.22, 0.30, -0.44), rf=(-0.10, 0.34, 0.07), lf=(0.10, 0.26, 0.07), rfr=(60, 0), lfr=(-60, 0), rk=(1, 0.4, 0.15), lk=(-1, 0.4, 0.15))
    h.func("sit", 2.6, lambda p: A.merge(sit, chest=(0, 12 - 1.5 * math.sin(2 * math.pi * p), 0), fk={"@coat1": (0, -62, 0), "@coat2": (0, -10, 0)}))
    h.clip("wave", [KK(0, base=ST), KK(0.25, "io", rh=(0.34, 0.12, 0.26), re=(1, 0, -0.6), chest=(-4, -2, 4), head=(6, -2, -6)), KK(0.45, "io", rh=(0.46, 0.12, 0.24)), KK(0.65, "io", rh=(0.30, 0.12, 0.28)), KK(0.85, "io", rh=(0.46, 0.12, 0.24)), KK(1.05, "io", rh=(0.30, 0.12, 0.28)), KK(1.4, "io", base=ST)])
    h.clip("cheer", [KK(0, base=ST), KK(0.18, "out", hip=(0, 0, -0.16), chest=(0, 12, 0), rh=(0.24, 0.20, -0.30), lh=(-0.24, 0.20, -0.30)), KK(0.40, "out", hip=(0, 0, 0.10), chest=(0, -10, 0), head=(0, -12, 0), rh=(0.20, 0.08, 0.46), lh=(-0.20, 0.08, 0.46), rf=(0.10, -0.06, 0.22), lf=(-0.10, -0.10, 0.20), rfr=(0, 40), lfr=(0, 40)),
                     KK(0.58, "in", hip=(0, 0, -0.10), rf=(0.12, 0, 0.085), lf=(-0.12, 0, 0.085), rfr=(-8, 0), lfr=(8, 0)), KK(0.95, "io", hip=(0, 0, 0), rh=(0.22, 0.10, 0.40)), KK(1.5, "io", base=ST)])
    # ท่านั่งเรือ/ขี่
    h.func("ride", 1.0, lambda p: A.merge(ST, hip=(0, 0, -0.30 + 0.02 * math.sin(2 * math.pi * p)), hrot=(0, 14, 0), chest=(0, 8, 0), head=(0, -18, 0), rh=(0.12, 0.40, -0.26), lh=(-0.12, 0.40, -0.26), rf=(0.30, 0.10, 0.12), lf=(-0.30, 0.10, 0.12), rk=(0.8, 1, 0), lk=(-0.8, 1, 0)))
    return h


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    obs = []
    info = []

    def done(m, name=None):
        m.material = mat
        ob = m.build(rig, obj_name=name or m.name)
        obs.append(ob)
        info.append(f"{ob.name}:{ob['tris']}")
        return ob
    mat = M.palette_rows("player_pal", [BASE_PAL])
    for bt, jaw in (("a", 1.06), ("b", 0.90)):
        m = model(f"head_{bt}")
        sc, ch = HD.head_chunk(jaw)
        m.field.append(sc)
        m.chunks.append(ch)
        # อ้างอิงเฉดในปาก/ใต้คางอ่อน ๆ จาก AO พอแล้ว
        done(m)
        f, uv = HD.face_patch(sc)
        fm = M.Model(f"face_{bt}", ao=0, material=mat)
        fm.chunks.append(f)
        ob = fm.build(rig, obj_name=f"face_{bt}")
        ob.data.uv_layers[0].data.foreach_set("uv", uv.reshape(-1))
        obs.append(ob)
    m = model("hair_cap")
    s, t = HD.cap()
    m.sculpt(s, tris=t)
    done(m)
    for i in range(1, 7):
        m = model(f"bang_{i}")
        HD.bangs(i, m)
        done(m)
    for i in range(1, 9):
        m = model(f"back_{i}")
        HD.backs(i, m)
        done(m)
    for n, fn in HD.ACC.items():
        m = model(f"acc_{n}")
        fn(m)
        done(m)
    for bt in ("a", "b"):
        done(casual(bt))
    clips(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    print(" ".join(info))
    print(NAME, "KB", M.export_glb(NAME, [rig.obj, *obs]) // 1024)


build()
