"""โจรท่อ (แรงค์ E) - มนุษย์หนูในเสื้อกันฝนขาด ปล้นของที่น้ำพัดมา ถือตะขอเกี่ยวฝาท่อ ชอบดักแทงข้างหลัง"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import humanoid as HU  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

NAME = "ratman"
PAL = {0: "#57505e", 1: "#384842", 2: "#1a2422", 3: "#7d6d55", 4: "#efe6cf", 5: "#a06a68", 6: "#2a2530", 20: "#9a9ca8", 21: "#8a4f34", 22: "#77747f", 24: "#ff7d33"}

BONES = HU.human_bones(1.46, shoulder=0.15, hip=0.085, arm=1.10, leg=0.90, extra=False)
hd = BONES["head"][1]
BONES["jaw"] = ("head", (0, hd[1] - 0.05, hd[2] + 0.025), (0, hd[1] - 0.20, hd[2] - 0.005))
BONES.update(HU.tail_bones("hips", [(0, 0.09, 0.72), (0, 0.24, 0.62), (0, 0.42, 0.55), (0, 0.60, 0.53), (0, 0.78, 0.56)]))
BONES["coat1"] = ("hips", (0, 0.09, 0.80), (0, 0.13, 0.58))
BONES["coat2"] = ("coat1", (0, 0.13, 0.58), (0, 0.16, 0.38))
TAIL = ["tail1", "tail2", "tail3", "tail4"]


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    h = {n: b[1] for n, b in BONES.items()}
    m = M.Model(NAME, PAL, ao=0.6)
    body = HU.body_sculpt(BONES, 0, voxel=0.0125, muscle=0.86, slim=0.86, waist=0.9, parts={"arms", "legs", "neck"}, adapt=0.35)
    body.add(S.ell((0, 0.004, h["hips"][2] + 0.01), (0.105, 0.082, 0.085)), 0.05, "hips")          # ลำตัวช่วงบนอยู่ใต้เสื้อ ไม่ต้องปั้น
    m.sculpt(body, tris=660)
    # มือและเท้าใหญ่มีกรงเล็บ
    hf = S.Sculpt(5, voxel=0.011, adapt=0.3)
    w = h["hand.L"]
    hf.add(S.ell((w[0] + 0.035, w[1] - 0.002, w[2] - 0.036), (0.030, 0.036, 0.042), (0, 45, 0)), 0.015, "hand.L", mir=True)
    for i, dy in enumerate((-0.030, -0.010, 0.012)):
        hf.add(S.cone((w[0] + 0.052, w[1] + dy, w[2] - 0.052), (w[0] + 0.060, w[1] + dy - 0.004, w[2] - 0.092), 0.0135, 0.010), 0.008, "hand.L", mir=True)
    hf.add(S.cone((w[0] + 0.022, w[1] - 0.030, w[2] - 0.030), (w[0] + 0.030, w[1] - 0.050, w[2] - 0.062), 0.012, 0.010), 0.008, "hand.L", mir=True)
    f = h["foot.L"]
    hf.add(S.ell((f[0], f[1] - 0.045, 0.032), (0.040, 0.105, 0.032)), 0.02, "foot.L", mir=True)
    hf.add(S.cone((f[0], f[1], f[2] + 0.02), (f[0], f[1] - 0.01, 0.045), 0.026, 0.030), 0.02, "foot.L", mir=True)
    for dx in (-0.026, 0, 0.026):
        hf.add(S.cone((f[0] + dx, f[1] - 0.125, 0.024), (f[0] + dx * 1.25, f[1] - 0.170, 0.016), 0.016, 0.009), 0.008, "foot.L", mir=True)
    hf.tube([(0, 0.07, 0.75), (0, 0.24, 0.62), (0, 0.42, 0.55), (0, 0.60, 0.53), (0, 0.78, 0.56)], [0.030, 0.024, 0.017, 0.011, 0.005], TAIL, k=0.012, n=16)
    m.sculpt(hf, tris=700, field=False)
    # หัวหนู
    z = hd[2]
    he = S.Sculpt(0, voxel=0.0105, adapt=0.3)
    he.add(S.ell((0, -0.005, z + 0.085), (0.082, 0.092, 0.082)), 0.03, "head")
    he.add(S.cone((0, -0.055, z + 0.070), (0, -0.195, z + 0.030), 0.055, 0.021), 0.03, "head")
    he.add(S.ell((0.040, -0.075, z + 0.100), (0.030, 0.034, 0.017), (24, 0, 20)), 0.014, "head", mir=True)
    he.cut(S.ell((0.046, -0.100, z + 0.082), (0.022, 0.026, 0.014), (22, 0, 28)), 0.006, mir=True)
    m.sculpt(he, tris=500, field=False)
    j = S.Sculpt(0, voxel=0.0095, adapt=0.3).add(S.cone((0, -0.050, z + 0.026), (0, -0.165, z + 0.004), 0.034, 0.013), 0.02, "jaw")
    m.sculpt(j, tris=120, field=False)
    m.sculpt(S.Sculpt(5, voxel=0.008).add(S.ell((0, -0.212, z + 0.034), (0.016, 0.013, 0.012)), 0.01, "head"), tris=40, field=False)
    m.add(S.slab([(-0.022, -0.002), (-0.004, 0.009), (0.022, 0.004), (0.004, -0.008)], 0.010, 24, "yz").xform(S.rot_xyz((22, 0, -26)), (0.047, -0.108, z + 0.084)), bone="head", mir=True)
    for sx in (-1, 1):                                                      # ฟันแทะ หู หนวด
        m.add(S.bbox((0.0075 * sx, -0.200, z + 0.004), (0.0065, 0.004, 0.020), 4, 0.002, (-8, 0, 0)), bone="head")
    for i in range(3):
        m.add(S.pipe([(0.022, -0.185, z + 0.028), (0.085, -0.205 + 0.018 * i, z + 0.040 - 0.020 * i)], (0.0022, 0.0008), 6, 3), bone="head", mir=True)
    # เสื้อกันฝนฮู้ด: โพรงลึกครอบหน้าผาก ปลายห้อยไปหลัง กะโหลกอยู่ข้างในทั้งใบ
    hood = S.Sculpt(1, voxel=0.0125, adapt=0.35, wsoft=0.035)
    hood.add(S.ell((0, 0.022, z + 0.094), (0.128, 0.142, 0.134)), 0.02, "head")
    hood.add(S.cone((0, 0.095, z + 0.170), (0, 0.225, z + 0.085), 0.072, 0.016), 0.06, "head")
    hood.add(S.ell((0, 0.030, z - 0.020), (0.128, 0.112, 0.060)), 0.06, "neck")
    hood.add(S.ell((0, 0.020, z - 0.065), (0.158, 0.120, 0.050)), 0.05, "chest")
    hood.cut(S.ell((0, -0.002, z + 0.082), (0.108, 0.126, 0.113)), 0.01)
    hood.cut(S.ell((0, -0.172, z + 0.058), (0.098, 0.150, 0.112)), 0.02)
    m.sculpt(hood, tris=600, field=False)
    for sx, notch in ((1, 0), (-1, 1)):                                     # หูใหญ่ขาดวิ่น ลู่หลัง โผล่จากรอยกรีดที่เย็บขอบไว้
        o = [(-0.030, -0.02), (0.034, -0.02), (0.072, 0.052), (0.066, 0.112), (0.030, 0.178), (-0.022, 0.138), (-0.048, 0.062)]
        if notch:
            o = [(-0.030, -0.02), (0.034, -0.02), (0.072, 0.052), (0.068, 0.096), (0.036, 0.094), (0.040, 0.140), (0.012, 0.150), (-0.026, 0.122), (-0.048, 0.060)]
        R = S.rot_xyz((-40, 38 * sx, 26 * sx))
        at = (0.092 * sx, 0.030, z + 0.150)
        flip = lambda ch: ch if sx > 0 else S.Chunk(ch.v * S.v3((-1, 1, 1)), [tuple(reversed(f)) for f in ch.f], ch.slot, None, ch.angle, fslot=ch.fslot)
        m.add(flip(S.slab(o, 0.014, 0, "xz", 0.006, (0, 0, 0))).xform(R, at), bone="head")
        m.add(flip(S.slab([(q[0] * 0.62, q[1] * 0.74 + 0.012) for q in o], 0.004, 5, "xz", 0, (0, -0.008, 0))).xform(R, at), bone="head")
        m.add(S.lathe([(0.040, -0.007), (0.047, 0.001), (0.038, 0.009)], 2, 8, at, axis=tuple(R @ S.v3((0, 0, 1)))), bone="head")
    s = h["chest"][2]
    tear = lambda k: (lambda t: 0.028 * math.sin(5 * t + k) + 0.022 * math.sin(11 * t + 2 * k))
    m.add(S.loft([dict(c=(0, 0.010, s + 0.150), r=(0.140, 0.092), bone="chest"), dict(c=(0, 0.004, s + 0.060), r=(0.166, 0.122), bone="chest"),
                  dict(c=(0, 0.006, s - 0.060), r=(0.150, 0.118), bone="spine"), dict(c=(0, 0.010, h["hips"][2] + 0.02), r=(0.152, 0.122), bone="hips"),
                  dict(c=(0, 0.028, h["hips"][2] - 0.120), r=(0.185, 0.152), bone={"hips": 0.55, "coat1": 0.45}, wob=lambda t: 1 + 0.05 * math.sin(6 * t)),
                  dict(c=(0, 0.045, h["hips"][2] - 0.250), r=(0.220, 0.188), bone={"hips": 0.35, "coat1": 0.35, "coat2": 0.30}, zwob=tear(1.0), wob=lambda t: 1 + 0.09 * math.sin(6 * t))], 1, 22, thick=0.010, angle=55))
    u, fo, ha = h["upperarm.L"], h["forearm.L"], h["hand.L"]
    d1, d2 = S.norm(S.v3(fo) - S.v3(u)), S.norm(S.v3(ha) - S.v3(fo))
    m.add(S.loft([dict(c=S.v3(u) - d1 * 0.02, r=0.066, dir=d1, bone="upperarm.L"), dict(c=S.v3(u) + d1 * 0.11, r=0.062, dir=d1, bone="upperarm.L"), dict(c=fo, r=0.064, dir=d1 + d2, bone={"upperarm.L": 0.5, "forearm.L": 0.5}),
                  dict(c=S.v3(fo) + d2 * 0.12, r=0.076, dir=d2, bone="forearm.L", zwob=tear(0.4))], 1, 12, thick=0.008, angle=55), mir=True)
    m.add(S.loft([dict(c=(0, 0.004, s - 0.045), r=(0.158, 0.127)), dict(c=(0, 0.006, s - 0.085), r=(0.156, 0.126))], 3, 18, thick=0.010), bone="spine")           # เชือกคาดเอว
    m.add(S.bbox((0.150, 0.050, s - 0.110), (0.040, 0.050, 0.055), 3, 0.014, (0, 8, 0)), bone="hips")                                                        # ถุงของโจร
    m.add(S.lathe([(0.0, -0.028), (0.024, -0.018), (0.024, 0.018), (0.0, 0.028)], 21, 8, (0.165, -0.015, s - 0.105)), bone="hips")
    # ฝาหม้อบุบที่ขโมยมา มัดสะพายหลังแทนโล่ (จุดเด่นด้านหลัง) กับเชือกสะพายเฉียง
    m.add(S.lathe([(0.150, 0.0), (0.157, 0.010), (0.112, 0.030), (0.030, 0.037), (0.022, 0.054), (0.0, 0.062)], 22, 13, (-0.012, 0.118, s + 0.030), axis=(0.10, 1, 0.16), notch=lambda t: 1 - 0.10 * math.exp(-((t - 0.9) / 0.28) ** 2)), bone={"chest": 0.5, "spine": 0.5})
    m.add(S.loft([dict(c=(0, 0.006, s + 0.050), r=(0.182, 0.136), rot=(0, 34, 0)), dict(c=(0.012, 0.006, s + 0.030), r=(0.182, 0.136), rot=(0, 34, 0))], 3, 16, thick=0.008), bone={"chest": 0.6, "spine": 0.4})
    for i in range(3):                                                      # ผ้าพันแข้ง
        p = S.v3(h["shin.L"]) * (0.62 - 0.17 * i) + S.v3(h["foot.L"]) * (0.38 + 0.17 * i)
        m.add(S.lathe([(0.040 - 0.003 * i, -0.017), (0.045 - 0.003 * i, 0), (0.040 - 0.003 * i, 0.017)], 3, 9, tuple(p), axis=(0.05, -0.10, 1)), bone="shin.L", mir=True)
    # ตะขอเกี่ยวฝาท่อ (มือขวา) + มีดเศษเหล็ก (มือซ้าย)
    hold = lambda ch, sd=".R": HU.hold(ch, BONES, sd)
    m.add(hold(S.pipe([(0, 0, -0.16), (0, 0, 0.46)], 0.012, 21, 7)), bone="grip.R")
    m.add(hold(S.pipe([(0, 0, 0.44), (0, -0.030, 0.55), (0, -0.120, 0.590), (0, -0.200, 0.520), (0, -0.205, 0.420)], (0.014, 0.017, 0.016, 0.012, 0.001), 20, 7, 12)), bone="grip.R")
    m.add(hold(S.loft([dict(c=(0, 0, -0.06), r=0.017), dict(c=(0, 0, 0.07), r=0.017)], 3, 8)), bone="grip.R")
    m.add(hold(S.slab([(0.012, 0.03), (-0.014, 0.03), (-0.030, 0.13), (-0.020, 0.25), (0.012, 0.17)], 0.009, 20, "yz", 0.004), ".L"), bone="grip.L")
    m.add(hold(S.loft([dict(c=(0, 0, -0.06), r=0.014), dict(c=(0, 0, 0.04), r=0.014)], 3, 7), ".L"), bone="grip.L")
    ob = m.build(rig)

    H = A.Humanoid(rig)
    K = A.K
    tail = lambda yaw=10, pitch=6, base=(0, 10): (lambda p: {**HU.wave(TAIL, p, yaw, pitch, base=base), "@coat1": (0, 4 + 3 * math.sin(2 * math.pi * p), 0), "@coat2": (0, 5 + 5 * math.sin(2 * math.pi * p - 1), 0)})
    B = A.merge(A.DEFAULT, HU.GUARD, hip=(0, 0, -0.135), hrot=(18, 26, 0), chest=(8, 30, 0), head=(-20, -48, 0),
                rh=(0.24, 0.20, -0.30), rw=(0.10, 0.55, 0.75), lh=(-0.18, 0.30, -0.28), lw=(0.25, 0.9, 0.2), rf=(0.17, -0.10, 0.075), lf=(-0.14, 0.20, 0.075))
    HU.breathe(H, "idle", B, 1.5, amp=1.6, sway=2.0, fk=tail())
    HU.stride(H, "move", 0.50, B, step=0.34, lift=0.20, lean=34, sink=0.13, twist=14, hold=("rh",), headup=-46, fk=tail(6, 5, (0, 42)))
    # ง้างตะขอ -> เกี่ยวลากเข้าหาตัว
    H.clip("attack1", [K(0, base=B), K(0.28, "out", hip=(0.02, -0.06, -0.16), hrot=(-34, 14, 0), chest=(-38, 10, 6), head=(52, -20, 0), rh=(0.36, -0.10, 0.22), rw=(0.25, -0.55, 0.8), lh=(-0.16, 0.38, -0.10), fk={"@tail1": (-20, 10, 0), "@tail3": (-25, 0, 0)}),
                       K(0.40, "in", hip=(-0.02, 0.16, -0.17), hrot=(30, 30, 0), chest=(42, 34, -6), head=(-46, -46, 0), rh=(-0.06, 0.52, -0.22), rw=(-0.55, 0.75, -0.35), lh=(-0.32, -0.05, -0.30), rf=(0.16, 0.22, 0.075), rfr=(-6, 0), fk={"@tail1": (25, 6, 0), "@tail3": (30, 0, 0)}),
                       K(0.52, "out", hrot=(44, 30, 0), chest=(56, 30, -8), rh=(-0.24, 0.30, -0.40), rw=(-0.95, 0.15, -0.3)),
                       K(0.85, "io", base=B, fk={"@tail1": (0, 0, 0), "@tail3": (0, 0, 0)})])
    # พุ่งแทงด้วยมีดซ้าย
    H.clip("attack2", [K(0, base=B), K(0.24, "out", hip=(0, -0.10, -0.24), hrot=(30, 30, 0), chest=(34, 26, 0), head=(-52, -44, 0), lh=(-0.30, -0.12, -0.34), lw=(0.1, 1, 0.1), rh=(0.24, 0.34, -0.14)),
                       K(0.36, "in", hip=(0, 0.30, -0.18), hrot=(-24, 32, 0), chest=(-34, 22, 0), head=(46, -42, 0), lh=(0.02, 0.60, -0.08), lw=(0.0, 1, 0.05), rh=(0.38, -0.12, -0.20), lf=(-0.12, 0.44, 0.075), rf=(0.16, -0.26, 0.10), rfr=(-20, 40)),
                       K(0.50, "out", hip=(0, 0.26, -0.18)), K(0.80, "io", base=B)])
    HU.hit_react(H, "hit", B, 0.38)
    HU.fall_back(H, "death", B, 0.95)
    HU.rise(H, "spawn", B, 0.85)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=1.35, radius=0.32, eye=1.1, walkSpeed=2.9, attacks=dict(
        attack1=dict(dur=0.87, hit=[0.38], shape="arc", range=1.7, arc=120), attack2=dict(dur=0.80, hit=[0.35], shape="line", range=2.1, width=0.8, lunge=1.0))))
    print(NAME, "tris", ob["tris"], "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


build()
