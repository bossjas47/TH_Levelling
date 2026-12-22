"""ตึกแถว ตึกพัง ตึกฉากหลัง และเรือนริมคลอง"""
import math

from city_street_parts import *  # noqa: F401,F403
from city_street_parts import S, np, piece, unit


# ================================================================ โครงตึกแถว
def shell(p, zs, top, back=True, roofc=0.9, par_front=True, hw=2.0, y0=-6.0, y1=6.0, side=WALL2, beam=CONC, th=0.16, sides=(-1, 1)):
    """ผนังข้างเรียบสนิทที่ x=±2 (ลายคาน-ผนังเปลือยแบบตึกแถว) ผนังหลัง ดาดฟ้า ขอบกันตก  zs = ระดับพื้นแต่ละชั้น (ตัวท้าย = ดาดฟ้า)"""
    lev = list(zs) + [top]
    for sx in sides:
        x = sx * hw
        for i in range(len(lev) - 1):
            a, b = lev[i], lev[i + 1]
            m = b - 0.34 if i < len(lev) - 2 else b
            for u, v, s in ((a, m, side), (m, b, beam)):
                if v - u < 0.01:
                    continue
                q = [(x, y0, u), (x, y1, u), (x, y1, v), (x, y0, v)]
                p.poly(q if sx > 0 else q[::-1], s, 0.85 if s == beam else 1.0)
    if back:
        with p.at(0, y1, 0, rz=180):
            for i in range(len(lev) - 1):
                p.rect(-hw, hw, lev[i], lev[i + 1], side if i % 2 == 0 else WALL2)
    r = zs[-1]
    if roofc:
        p.flat(-hw + th, hw - th, y0 + th, y1 - th, r, CONC2, roofc)
    if top > r + 0.05:
        o = [(-hw, y0), (hw, y0), (hw, y1), (-hw, y1)]
        n = [(-hw + th, y0 + th), (hw - th, y0 + th), (hw - th, y1 - th), (-hw + th, y1 - th)]
        for i in range(4):
            j = (i + 1) % 4
            if i == 0 and not par_front:
                continue
            p.poly([(*o[i], top), (*o[j], top), (*n[j], top), (*n[i], top)], beam)
            p.poly([(*n[i], top), (*n[j], top), (*n[j], r), (*n[i], r)], side, 0.8)


GOODS = [RED, CREAM, BRASS, BLUE, LEAF, ACC2, ACC, RUST]


def wares(p, x0, x1, z, h, n, y=0.0, k=0.7):
    """ของวางเรียงบนชั้น (เห็นด้านหน้าอย่างเดียว): กล่อง ขวดคอแคบ โถ"""
    w = (x1 - x0) / n
    for g in range(n):
        x = x0 + w * (g + p.rng.uniform(0.05, 0.16))
        ww, hh, s, c = w * p.rng.uniform(0.62, 0.8), h * p.rng.uniform(0.45, 1.0), p.rng.choice(GOODS), k * p.rng.uniform(0.6, 1.25)
        if p.rng.random() < 0.45:
            m = x + ww / 2
            nk = ww * 0.17
            p.poly([(x, y, z), (x + ww, y, z), (x + ww, y, z + hh * 0.58), (m + nk, y, z + hh), (m - nk, y, z + hh), (x, y, z + hh * 0.58)], s, c)
        else:
            p.rect(x, x + ww, z, z + hh * 0.8, s, y, c)


def lit(p, x, z, col=L_WARM, r=2.7, pw=0.9, y=-0.7):
    """แสงหน้าต่างที่ล้นมาเปื้อนผนังรอบ ๆ"""
    p.glow(x, y, z, col, r, pw)


def rear(p, zs, y=6.0, seed=0):
    """หลังตึก: หน้าต่างเล็ก ท่อ คอมแอร์"""
    with p.at(0, y, 0, rz=180):
        for i in range(len(zs) - 1):
            z = zs[i] + 1.1
            on = (i + seed) % 3 == 1
            pane(p, 0.35, 1.35, z, z + 1.2, WARM if on else GLASS, -0.03, 1, 0, 0.06, IRON)
            if on:
                ledge(p, 0.25, 1.45, z - 0.1, 0.1, 0.14, CONC)
                lit(p, 0.85, z + 0.6)
        p.box(-1.5, -1.32, -0.16, 0, 0, zs[-1] - 0.3, ZINC, skip="btd", c=0.8)
        aircon(p, -0.45, zs[1] + 0.5)


def room(p, x0, x1, z0, z1, d, slot=WARM, k=1.0, shelves=3, goods=12, y=0.0, lamp=True, glow=True, col=L_WARM):
    """ห้องในร้านที่มองทะลุเข้าไปเห็น: ผิวเรืองไล่แสงจากเพดานลงพื้น + ชั้นวางของเงาดำ"""
    a, b = y, y + d
    p.rect(x0, x1, z0, z1, slot, b, [0.16 * k, 0.16 * k, 0.72 * k, 0.72 * k])
    p.poly([(x0, a, z0), (x0, b, z0), (x0, b, z1), (x0, a, z1)], slot, [0.05 * k, 0.12 * k, 0.55 * k, 0.24 * k])
    p.poly([(x1, a, z1), (x1, b, z1), (x1, b, z0), (x1, a, z0)], slot, [0.24 * k, 0.55 * k, 0.12 * k, 0.05 * k])
    p.poly([(x0, a, z1), (x0, b, z1), (x1, b, z1), (x1, a, z1)], slot, [0.18 * k, 0.6 * k, 0.6 * k, 0.18 * k])
    p.poly([(x1, a, z0), (x1, b, z0), (x0, b, z0), (x0, a, z0)], slot, [0.07 * k, 0.2 * k, 0.2 * k, 0.07 * k])
    if lamp:
        xm = (x0 + x1) / 2
        w = min(0.55, (x1 - x0) * 0.3)
        p.box(xm - w, xm + w, a + d * 0.35, a + d * 0.35 + 0.1, z1 - 0.16, z1 - 0.06, BULB if slot == WARM else slot, skip="b")
    if shelves:
        h = (z1 - z0) * 0.72 / shelves
        per = max(1, goods // shelves)
        for i in range(shelves):
            z = z0 + 0.35 + h * i
            p.rect(x0 + 0.05, x1 - 0.05, z, z + 0.05, WOODD, b - 0.12, 0.8)
            wares(p, x0 + 0.1, x1 - 0.1, z + 0.05, h * 0.78, per, b - 0.10)
    if glow:
        p.glow((x0 + x1) / 2, a + 0.5, z1 - 0.35, col, 4.6, 1.3 * k)
        p.glow((x0 + x1) / 2, a - 1.0, z0 + (z1 - z0) * 0.62, col, 5.2, 0.75 * k)


# ================================================================ ตึกแถว 6 แบบ
@piece("shop_a", row="ochre", budget=900, amb=(0.60, 0.61, 0.74), aod=1.2, fade=(3, 12, 0.8), box=[2, 6], light={"color": "#ffb45e", "z": 2.6, "y": -6.9, "range": 9}, sign=[1.7, -6.1, 4.1])
def shop_a(p):
    """ตึกหัวโค้งเก่า 3 ชั้น: หน้าต่างโค้งบานเกล็ด ระเบียงลูกมะหวด หน้าบันมน ร้านชำเปิดไฟอุ่น"""
    zs = [0, 3.7, 6.95, 9.95]
    shell(p, zs, 10.45, par_front=False)
    rear(p, zs)
    with p.at(0, -6, 0):
        p.wall(-2, 2, 0, 3.7, WALL, [(-1.55, 1.55, 0.14, 2.95)])
        room(p, -1.55, 1.55, 0.14, 2.95, 1.7, goods=18)
        p.box(-1.7, 1.7, -0.3, 0, 0, 0.14, CONC, skip="bd")
        # ประตูเฟี้ยมไม้
        for sx in (-1, 1):
            with p.at(sx * 1.55, -0.02, 0.14, rz=sx * 62):
                x0, x1 = (0, 0.5) if sx < 0 else (-0.5, 0)
                p.box(x0, x1, -0.03, 0.03, 0, 2.7, ACC, skip="td")
                for z in (0.25, 1.05, 1.85):
                    p.rect(x0 + 0.09, x1 - 0.09, z, z + 0.62, WOODD, -0.045)
        # โต๊ะขายของ
        p.box(-1.3, 0.35, -0.1, 0.45, 0.14, 0.95, WOOD, skip="bd", t=WOODL)
        for i, (w, h, s) in enumerate(((0.34, 0.22, RED), (0.26, 0.34, BRASS), (0.36, 0.18, LEAFL), (0.2, 0.3, CREAM))):
            p.box(-1.22 + i * 0.4, -1.22 + i * 0.4 + w, 0, 0.3, 0.95, 0.95 + h, s, skip="bd")
        awning(p, -1.92, 1.92, 3.5, 2.92, 1.5, 9)
        # ชั้น 2 หน้าต่างโค้งสามช่อง
        p.grid(-2, 2, 3.7, 6.95, 4, 2, WALL)
        ledge(p, -2, 2, 3.7, 0.2, 0.16, TRIM)
        for i, x in enumerate((-1.16, 0, 1.16)):
            o = arch(x - 0.33, x + 0.33, 4.5, 6.15, 4)
            on = i != 2
            p.poly([(a, -0.02, b) for a, b in o], WARM if on else GLASS, [0.25, 0.25] + [0.92] * 5 if on else 1.0)
            if on:
                lit(p, x, 5.4)
            stroke(p, [(x, 4.5), (x, 6.15)], 0.05, WOODD, -0.04)
            stroke(p, [(x - 0.33, 5.2), (x + 0.33, 5.2)], 0.05, WOODD, -0.045)
            stroke(p, [(x + 0.38, 4.44)] + arch(x - 0.38, x + 0.38, 4.44, 6.24, 4)[2:] + [(x - 0.38, 4.44)], 0.12, TRIM, -0.09)
            ledge(p, x - 0.5, x + 0.5, 4.32, 0.12, 0.2, TRIM, "lr")
            if i != 1:
                sx = -1 if i == 0 else 1
                with p.at(x + sx * 0.42, -0.06, 4.46, rz=-sx * 28):
                    a, b = (-0.34, 0) if sx < 0 else (0, 0.34)
                    p.box(a, b, -0.04, 0, 0, 1.42, ACC, skip="bd")
                    for z in (0.12, 0.44, 0.76, 1.08):
                        p.rect(a + 0.05, b - 0.05, z, z + 0.22, WOODD, -0.05, 0.9)
        # ชั้น 3 ระเบียงลึก
        p.wall(-2, 2, 6.95, 9.95, WALL, [(-1.5, 1.5, 7.2, 9.3)])
        ledge(p, -2, 2, 6.95, 0.22, 0.2, TRIM)
        p.reveal(-1.5, 1.5, 7.2, 9.3, 0, 0.9, WALL, c=1.0, ci=0.7)
        p.rect(-1.5, 1.5, 7.2, 9.3, WALL2, 0.9)
        pane(p, -0.95, 0.1, 7.2, 9.0, WARM, 0.88, 1, 2, 0.06, WOODD)
        pane(p, 0.5, 1.2, 7.9, 8.9, WARM, 0.88, 0, 0, 0.05, WOODD, k=0.8, deco="cat")
        p.glow(-0.4, 0.4, 8.6, L_WARM, 3.0, 0.9)
        ledge(p, -1.55, 1.55, 7.86, 0.1, 0.1, TRIM)
        for i in range(8):
            x = -1.33 + i * 0.38
            p.box(x - 0.055, x + 0.055, -0.06, 0.05, 7.17, 7.86, TRIM, skip="btd")
        # หน้าบันมน
        o = [(-2, 9.95), (2, 9.95), (2, 10.45), (1.25, 10.5), (1.02, 10.85), (0.55, 11.2), (0, 11.32), (-0.55, 11.2), (-1.02, 10.85), (-1.25, 10.5), (-2, 10.45)]
        p.prism(o, 0, 0.2, WALL, edge=TRIM, back=True, skip=(0, 1, 10))
        ledge(p, -2, 2, 9.86, 0.2, 0.26, TRIM)
        p.poly([(a, -0.05, b) for a, b in circle(0, 10.62, 0.36, 10)], TRIM)
        p.poly([(a, -0.07, b) for a, b in circle(0, 10.62, 0.27, 8)], ACC)
        for sx in (-1, 1):
            p.box(sx * 1.83 - 0.13, sx * 1.83 + 0.13, -0.05, 0.21, 10.4, 10.62, TRIM, skip="d")
            octa(p, sx * 1.80, 0.08, 10.8, 0.19, TRIM)
            p.box(sx * 1.88 - 0.12, sx * 1.88 + 0.12, -0.07, 0, 3.9, 9.86, TRIM, skip="btd")
        aircon(p, 1.32, 3.98)
        cable(p, (-2, -0.12, 3.62), (2, -0.12, 3.58), 0.12, 4, 0.03)
    # ดาดฟ้า
    tank(p, -0.95, 2.6, 9.95)
    with p.at(0.85, 3.2, 9.95):
        shed(p, -0.9, 0.9, -1.2, 2.0, 0, 1.98, 2.335, WALL2)
        pane(p, -0.55, 0.15, 0.1, 1.75, WOODD, -1.22, 0, 1, c=0.8)
        tin(p, -1.05, 1.05, 2.35, 1.95, 3.6, 5, y=2.1, lip=0.08)


@piece("shop_b", row="sage", budget=900, amb=(0.60, 0.62, 0.74), aod=1.2, fade=(4, 15, 0.8), box=[2, 6], light={"color": "#bfe6ff", "z": 2.7, "y": -7.0, "range": 8}, sign=[-1.7, -6.6, 4.6])
def shop_b(p):
    """ตึกครีบปูนยุค 70: ครีบตั้งแบ่งช่อง บันไดบล็อกแก้วเรืองแสงเย็น ประตูม้วนยกครึ่งบาน ดาดฟ้าถังน้ำคู่"""
    zs = [0, 3.6, 6.7, 9.8, 12.9]
    shell(p, zs, 13.7)
    rear(p, zs, seed=1)
    with p.at(0, -6, 0):
        p.wall(-2, 2, 0, 3.6, WALL2, [(-1.75, 0.5, 0.12, 2.8), (0.8, 1.7, 0.12, 2.6)])
        room(p, -1.75, 0.5, 0.12, 2.8, 1.8, goods=12, shelves=2, lamp=False)
        shutter(p, -1.78, 0.53, 1.72, 2.85, 7, ZINC, -0.03, 0.06)
        p.box(-1.8, 0.55, -0.1, -0.02, 1.62, 1.72, IRON, skip="b")
        # ช่องบันไดขึ้นตึก
        p.reveal(0.8, 1.7, 0.12, 2.6, 0, 0.7, COOL, c=0.18, ci=0.5)
        p.rect(0.8, 1.7, 0.12, 2.6, COOL, 0.7, [0.2, 0.2, 0.75, 0.75])
        for i in range(4):
            p.box(0.8, 1.7, 0.5 - i * 0.12, 0.7, 0.12 + i * 0.3, 0.42 + i * 0.3, CONC2, skip="blrd", c=0.8)
        p.glow(1.25, -0.2, 2.2, L_COOL, 3.2, 0.9)
        # ป้ายกล่อง + กันสาดปูน
        p.box(-1.9, 1.9, -0.28, 0, 2.95, 3.55, ACC, skip="b")
        p.poly([(q[0], -0.3, q[1]) for q in circle(-1.3, 3.25, 0.2, 8)], NEONC, 0.9)
        p.poly([(q[0], -0.31, q[1]) for q in circle(-1.3, 3.25, 0.09, 6)], ACC, 0.5)
        stroke(p, [(-0.85, 3.25), (-0.55, 3.38), (-0.25, 3.12), (0.05, 3.38), (0.35, 3.12), (0.65, 3.38), (0.95, 3.25), (1.6, 3.25)], 0.07, NEONB, -0.3, c=0.9)
        p.glow(0, -1.1, 3.1, L_TEAL, 2.6, 0.35)
        p.box(-2, 2, -1.35, 0, 3.72, 3.9, CONC, skip="b", c=1.0, cb=0.7)
        for x in (-1.1, 0.9):
            p.flat(x - 0.2, x + 0.2, -0.95, -0.6, 3.71, BULB, up=False)
            p.glow(x, -0.8, 3.5, L_BULB, 3.4, 0.8)
        # ครีบตั้งและหน้าต่าง
        p.grid(-2, 2, 3.6, 13.7, 2, 3, WALL)
        for x in (-1.93, -0.60, 0.60, 1.93):
            p.box(x - 0.07, x + 0.07, -0.62, 0, 3.9, 13.3, TRIM, skip="bd")
        for k in range(3):
            z = zs[k + 1]
            for x0, x1, on in ((-1.86, -0.67, k != 1), (0.67, 1.86, k == 1)):
                pane(p, x0, x1, z + 1.15, z + 2.35, WARM if on else GLASS, -0.03, 2, 0, 0.06, IRON, k=(1, 0.7, 0.85)[k], deco=("blind", "man", "plant")[k] if on else "")
                ledge(p, x0, x1, z + 0.98, 0.14, 0.30, CONC)
                if on:
                    lit(p, (x0 + x1) / 2, z + 1.8)
            p.box(-0.53, 0.53, -0.5, 0, z + 3.0, z + 3.12, TRIM, skip="blr")
        aircon(p, -1.26, 4.0)
        aircon(p, 1.26, 7.12)
        aircon(p, 1.26, 10.2)
        # บล็อกแก้วช่องบันได
        for k in range(3):
            z = zs[k + 1] + 0.35
            p.rect(-0.5, 0.5, z, z + 2.55, COOL, -0.05, [0.30, 0.30, 0.62, 0.62] if k != 2 else [0.12, 0.12, 0.3, 0.3])
            for i in range(1, 4):
                p.rect(-0.5 + i * 0.25 - 0.025, -0.5 + i * 0.25 + 0.025, z, z + 2.55, TRIM, -0.08, 0.6)
            for i in range(0, 8):
                p.rect(-0.5, 0.5, z + i * 0.364 - 0.025, z + i * 0.364 + 0.025, TRIM, -0.084, 0.6)
            lit(p, 0, z + 1.3, L_COOL, 2.6, 0.7 if k != 2 else 0.3)
        p.box(-1.995, 1.995, -0.7, 0, 13.2, 13.36, TRIM, skip="b")
        cable(p, (-2, -0.75, 4.15), (2, -0.75, 4.05), 0.18, 4, 0.03)
    tank(p, -0.95, -2.9, 12.9)
    tank(p, 0.65, -2.6, 12.9, 0.55, 1.35, 0.9)
    p.box(-1.8, 0.4, 2.0, 5.0, 12.9, 15.1, WALL2, skip="d")
    p.box(-1.95, 0.55, 1.8, 5.2, 15.1, 15.22, CONC, skip="d")
    pane(p, -0.9, -0.1, 13.0, 14.7, IRON, 1.98, 0, 1, c=0.8)
    p.tube([(1.5, 3.2, 12.9), (1.5, 3.2, 16.2)], 0.035, IRON, 3)
    for z, w in ((15.9, 0.5), (15.5, 0.75), (15.1, 0.95)):
        p.tube([(1.5 - w, 3.2, z), (1.5 + w * 0.5, 3.2, z)], 0.022, IRON, 3)


@piece("shop_c", row="rose", budget=900, amb=(0.60, 0.60, 0.73), aod=1.2, fade=(4, 16, 0.78), box=[2, 6], light={"color": "#ff9a5a", "z": 2.6, "y": -7.2, "range": 9}, sign=[1.8, -6.1, 5.0])
def shop_c(p):
    """ตึกกรงนก 5 ชั้น: กรงเหล็กดัดซ้อนชั้น กระถางล้น ผ้าตาก คอมแอร์เรียง ร้านก๋วยเตี๋ยวโคมแดงชั้นล่าง"""
    zs = [0, 3.5, 6.4, 9.3, 12.2, 15.0]
    shell(p, zs, 15.6)
    rear(p, zs, seed=2)
    with p.at(0, -6, 0):
        p.wall(-2, 2, 0, 3.5, WALL, [(-1.7, 1.7, 0.1, 2.9)])
        room(p, -1.7, 1.7, 0.1, 2.9, 2.0, goods=8, shelves=2)
        # เคาน์เตอร์ก๋วยเตี๋ยวสแตนเลส + ตู้กระจกไฟ
        p.box(-1.65, -0.1, -0.35, 0.35, 0.1, 0.95, STEEL, skip="bd")
        p.box(-1.55, -0.65, -0.3, 0.15, 0.95, 1.55, WARM, skip="bd", c=0.7, cb=0.3, t=IRON)
        p.lathe([(0.2, 0), (0.24, 0.34)], STEEL, 6, (-0.35, -0.05, 0.95), angle=70)
        tin(p, -1.98, 1.98, 3.45, 2.95, 1.75, 7, ACC, two=True, c=0.9)
        for x in (-1.35, 0.2, 1.3):
            lantern(p, x, -1.5, 2.45, 0.23, seg=5, rng=3.0, pw=0.7)
        p.grid(-2, 2, 3.5, 15.6, 2, 4, WALL)
        for k in range(4):
            z = zs[k + 1]
            ledge(p, -2, 2, z - 0.08, 0.16, 0.12, TRIM)
        # ชั้น 2 กรงเต็มหน้า ต้นไม้ล้น
        z = 4.45
        pane(p, -1.5, -0.1, z, z + 1.45, WARM, -0.03, 1, 0, 0.06, WOODD, curtain=0.4)
        pane(p, 0.3, 1.5, z, z + 1.45, WARM, -0.03, 1, 0, 0.06, WOODD, k=0.8, deco="blind")
        lit(p, -0.6, z + 0.8)
        lit(p, 0.9, z + 0.8)
        cage(p, -1.65, 1.65, z - 0.25, z + 1.6, 0.62, 8, 3)
        hedge(p, -1.55, 0.1, -0.35, z - 0.2, 0.62, 0.18, 4)
        snake(p, 0.75, -0.35, z - 0.2, 0.75, 4)
        rosette(p, 1.3, -0.4, z - 0.15, 0.42, 5, 0.9, two=False)
        # ชั้น 3 กรงเล็กซ้าย + คอมคู่
        z = 7.35
        pane(p, -1.45, -0.35, z, z + 1.4, GLASS, -0.03, 1, 0, 0.06, WOODD)
        pane(p, 0.25, 1.45, z, z + 1.4, WARM, -0.03, 1, 0, 0.06, WOODD, k=0.75, deco="plant")
        lit(p, 0.85, z + 0.7)
        cage(p, -1.6, -0.2, z - 0.2, z + 1.5, 0.6, 5, 3)
        cloth(p, -1.25, z + 1.3, 0.42, 0.75, CREAM, -0.42)
        cloth(p, -0.7, z + 1.3, 0.5, 0.6, BLUE, -0.42)
        aircon(p, 1.3, z - 0.78)
        # ชั้น 4 ระเบียงตากผ้า
        z = 9.4
        p.box(-1.8, 1.8, -0.85, 0, z, z + 0.14, CONC, skip="b")
        pane(p, -1.2, 0.0, z + 0.14, z + 2.2, WARM, -0.03, 1, 2, 0.06, WOODD)
        pane(p, 0.6, 1.5, z + 1.0, z + 2.1, GLASS, -0.03, 1, 0, 0.06, WOODD)
        lit(p, -0.6, z + 1.2)
        with p.at(0, 0, 0):
            bars(p, -1.8, 1.8, z + 0.14, z + 1.05, 11, 0, IRON, -0.82, 0.045)
            p.box(-1.8, 1.8, -0.86, -0.80, z + 1.02, z + 1.1, IRON, skip="bd")
        p.tube([(-1.75, -0.6, z + 2.1), (1.75, -0.6, z + 2.1)], 0.02, IRON, 3)
        for x, w, h, s in ((-1.45, 0.4, 0.7, RED), (0.35, 0.5, 0.85, CREAM), (0.95, 0.42, 0.6, ACC), (1.45, 0.4, 0.8, LEAF)):
            cloth(p, x, z + 2.08, w, h, s, -0.6)
        # ชั้น 5 กรง + ผ้าใบฟ้า
        z = 13.1
        pane(p, -1.4, 0.2, z, z + 1.3, COOL, -0.03, 2, 0, 0.06, WOODD, c=[0.25, 0.4, 0.7, 0.5])
        lit(p, -0.6, z + 0.6, L_COOL, 2.4, 0.6)
        cage(p, 0.35, 1.7, z - 0.3, z + 1.3, 0.6, 5, 3)
        pane(p, 0.55, 1.5, z, z + 1.2, GLASS, -0.03, 1, 0, 0.06, WOODD)
        rosette(p, 1.0, -0.32, z - 0.25, 0.5, 5, 1.0, two=False)
        aircon(p, -1.35, z - 0.80)
        p.poly([(-1.7, -0.95, z + 1.42), (0.3, -0.95, z + 1.36), (0.3, 0, z + 1.85), (-1.7, 0, z + 1.85)], BLUE, two=True)
        p.box(-1.98, -1.82, -0.16, 0, 3.5, 15.2, ZINC, skip="btd", c=0.85)
    tank(p, 1.0, -3.6, 15.0, 0.6, 1.5, 0.7)
    with p.at(-0.4, 1.8, 15.0):
        shed(p, -1.4, 1.4, -1.5, 2.6, 0, 2.12, 2.655, ZINC, 0.85)
        tin(p, -1.6, 1.6, 2.7, 2.1, 4.6, 6, RUST, y=2.9, lip=0.1)
        pane(p, -0.9, 0.0, 0.7, 1.7, WARM, -1.53, 1, 0, 0.06, IRON)
    dish(p, -1.45, -4.6, 15.6, 0.42, 25)


@piece("shop_d", row="teal", budget=900, amb=(0.60, 0.62, 0.74), aod=1.2, fade=(4, 15, 0.8), box=[2, 6], light={"color": "#ffc06a", "z": 2.6, "y": -7.0, "range": 9}, sign=[1.75, -6.1, 4.2])
def shop_d(p):
    """ตึกสวนระเบียง 4 ชั้น: ระเบียงยื่นสลับซ้ายขวา ไม้เลื้อยไหลลงมา ร้านกาแฟกระจกบานใหญ่ ดาดฟ้าศาลาไฟหลอด"""
    zs = [0, 3.6, 6.65, 9.7, 12.75]
    shell(p, zs, 13.3)
    rear(p, zs, seed=0)
    with p.at(0, -6, 0):
        # หน้าร้านกระจก
        p.wall(-2, 2, 0, 3.6, WALL2, [(-1.75, 1.75, 0.12, 2.75)])
        room(p, -1.75, 1.75, 0.12, 2.75, 1.6, goods=8, shelves=2)
        for x in (-1.72, -0.62, 0.38, 1.72):
            p.box(x - 0.05, x + 0.05, -0.05, 0.03, 0.12, 2.75, WOODD, skip="btd")
        p.box(-1.75, 1.75, -0.05, 0.03, 2.05, 2.15, WOODD, skip="b")
        p.rect(-1.7, -0.65, 0.12, 0.72, WOOD, -0.03)
        p.rect(0.4, 1.7, 0.12, 0.72, WOOD, -0.03)
        p.box(-1.95, 1.95, -0.9, 0, 0, 0.12, WOOD, skip="bd", t=WOODL)
        # กันสาดไม้ระแนง + ไฟหลอดเรียง
        p.box(-1.95, 1.95, -1.25, 0, 2.95, 3.07, WOOD, skip="b")
        p.box(-1.95, 1.95, -1.3, -1.25, 2.9, 3.35, ACC, skip="d")
        for i in range(7):
            octa(p, -1.68 + i * 0.56, -1.36, 3.12, 0.08, BULB, seg=3)
        p.glow(-0.9, -1.6, 3.0, L_BULB, 3.0, 0.7)
        p.glow(0.9, -1.6, 3.0, L_BULB, 3.0, 0.7)
        for x in (-1.6, 1.62):
            pot(p, x, -0.62, 0.12, 0.2, 0.36)
            snake(p, x, -0.62, 0.4, 0.85, 5)
        # ผนังบน
        p.grid(-2, 2, 3.6, 13.3, 2, 3, WALL)
        for k in range(3):
            z = zs[k + 1]
            sg = -1 if k % 2 == 0 else 1
            x0, x1 = (-1.95, 0.75) if sg < 0 else (-0.75, 1.95)
            d = 1.05
            on = k != 1
            # ประตูระเบียง + หน้าต่างอีกฝั่ง
            a = x0 + 0.35 if sg < 0 else x1 - 1.75
            pane(p, a, a + 1.4, z + 0.16, z + 2.3, WARM, -0.03, 1, 1, 0.07, WOODD, curtain=0.0 if on else 0.6)
            lit(p, a + 0.7, z + 1.4, pw=1.0 if on else 0.6)
            b = 1.0 if sg < 0 else -1.75
            pane(p, b, b + 0.75, z + 1.05, z + 2.15, GLASS if k else WARM, -0.03, 1, 0, 0.06, WOODD)
            ledge(p, b - 0.1, b + 0.85, z + 0.93, 0.12, 0.16, TRIM, "lr")
            # พื้นระเบียง ราวไม้
            p.box(x0, x1, -d, 0, z, z + 0.16, TRIM, skip="b", cb=0.75)
            p.box(x0, x1, -d, -d + 0.07, z + 0.95, z + 1.05, WOOD, skip="bd")
            n = 6
            for i in range(n):
                x = x0 + 0.05 + (x1 - x0 - 0.1) * i / (n - 1)
                p.rect(x - 0.07, x + 0.07, z + 0.16, z + 0.95, WOOD, -d + 0.02, 0.9)
            for x, s in ((x0, -1), (x1, 1)):
                q = [(x, 0, z + 0.55), (x, -d, z + 0.55), (x, -d, z + 1.0), (x, 0, z + 1.0)]
                p.poly(q if s < 0 else q[::-1], WOOD, 0.8, two=True)
            # กระบะต้นไม้ห้อย
            p.box(x0 + 0.1, x1 - 0.1, -d - 0.22, -d, z + 0.62, z + 0.88, RUST, skip="b")
            hedge(p, x0 + 0.05, x1 - 0.05, -d - 0.05, z + 0.80, 0.55, 0.22, 5)
            vine(p, x0 + 0.45 if sg < 0 else x1 - 0.45, -d - 0.26, z + 0.75, 1.4, 5, 0.36)
            vine(p, x1 - 0.7 if sg < 0 else x0 + 0.7, -d - 0.26, z + 0.75, 0.9, 3, 0.36)
        aircon(p, -1.35, 7.05)
    # ดาดฟ้าศาลา
    for x in (-1.6, 1.6):
        for y in (-5.2, -2.2):
            p.tube([(x, y, 12.75), (x, y, 15.1)], 0.06, WOOD, 4)
    for i in range(4):
        p.box(-1.85, 1.85, -5.3 + i * 1.0, -5.16 + i * 1.0, 15.1, 15.22, WOOD, skip="dlr")
    bulbs_on(p, (-1.6, -5.2, 15.05), (1.6, -5.2, 15.05), 0.35, 5)
    with p.at(0, -5.7, 0):
        hedge(p, -1.75, 1.75, 0, 13.15, 0.95, 0.22, 5)
    tank(p, 0.9, 3.4, 12.75)


@piece("shop_e", row="timber", budget=900, amb=(0.62, 0.61, 0.72), aod=1.2, fade=(3, 11, 0.85), box=[2, 6], light={"color": "#ff8a4a", "z": 2.7, "y": -7.0, "range": 9}, sign=[-1.75, -6.1, 3.9])
def shop_e(p):
    """บ้านไม้เก่าหลังคาลาด 2 ชั้นครึ่ง: ผนังกันไฟขั้นบันได บานเฟี้ยม ระเบียงไม้โคมแดง ร้านยาสมุนไพรลิ้นชักเต็มผนัง"""
    eave, ridge = 7.5, 10.0
    # ผนังกันไฟสองข้าง (ขั้นบันได)
    prof = [(-6, 0), (6, 0), (6, 8.4), (4.4, 8.4), (4.4, 9.25), (2.4, 9.25), (2.4, 9.9), (1.0, 9.9), (1.0, 10.55), (-1.0, 10.55), (-1.0, 9.9), (-2.4, 9.9), (-2.4, 9.25), (-4.4, 9.25), (-4.4, 8.4), (-6, 8.4)]
    for sx in (-1, 1):
        q = [(sx * 2, y, z) for y, z in prof]
        p.poly(q if sx > 0 else q[::-1], WALL2, [0.75 + 0.25 * min(z / 8, 1) for _, z in (prof if sx > 0 else prof[::-1])])
        q = [(sx * 1.78, y, z) for y, z in [(6, 7.0)] + prof[2:] + [(-6, 7.0)]]
        p.poly(q[::-1] if sx > 0 else q, WALL2, 0.8)
        for i in range(2, len(prof) - 1):
            (ya, za), (yb, zb) = prof[i], prof[i + 1]
            a, b = 1.78 * sx, 2.0 * sx
            lo, hi = min(a, b), max(a, b)
            p.poly([(lo, yb, zb), (hi, yb, zb), (hi, ya, za), (lo, ya, za)], TRIM)
        p.rect(lo, hi, 3.7, 8.4, WALL2, -6.0)
    # หลังคากระเบื้องสองลาด
    tin(p, -1.78, 1.78, ridge, eave - 0.3, 6.9, 9, ACC, y=0, rib=0.09, lip=0.16)
    with p.at(0, 0, 0, rz=180):
        tin(p, -1.78, 1.78, ridge, eave, 6.1, 9, ACC, y=0, rib=0.09, two=False, lip=0.12)
        p.rect(-2, 2, 0, eave + 0.1, WALL2, -6.0)
        pane(p, -1.2, 0.1, 4.6, 5.9, WARM, -6.03, 1, 0, 0.07, WOODD)
        pane(p, 0.4, 1.3, 0.1, 2.2, WOODD, -6.03, 0, 1, c=0.8)
    p.box(-1.78, 1.78, -0.14, 0.14, ridge - 0.02, ridge + 0.2, TRIM, skip="dlr")
    with p.at(0, -6, 0):
        p.wall(-2, 2, 0, 3.7, WALL2, [(-1.65, 1.65, 0.12, 2.8)])
        room(p, -1.65, 1.65, 0.12, 2.8, 1.5, shelves=0)
        # ตู้ลิ้นชักยา
        p.box(-1.5, 1.5, 1.2, 1.5, 0.12, 1.75, WOOD, skip="bdlr", t=WOODL)
        for i in range(1, 7):
            p.rect(-1.5 + i * 0.43 - 0.02, -1.5 + i * 0.43 + 0.02, 0.2, 1.7, WOODD, 1.185)
        for i in range(1, 4):
            p.rect(-1.5, 1.5, 0.12 + i * 0.4 - 0.02, 0.12 + i * 0.4 + 0.02, WOODD, 1.18)
        wares(p, -1.4, 1.4, 1.76, 0.55, 8, 1.3)
        p.box(-1.55, 0.1, -0.12, 0.4, 0.12, 0.95, WOOD, skip="bd", t=WOODL)
        for x, s in ((0.55, CREAM), (1.05, ACC2), (1.45, CREAM)):
            p.lathe([(0.17, 0), (0.23, 0.2), (0.19, 0.42)], s, 6, (x, -0.15, 0.1), angle=70, c=[0.6, 0.9, 1.0])
            p.poly([(x + 0.17 * math.cos(a * 1.047), -0.15 + 0.17 * math.sin(a * 1.047), 0.525) for a in range(6)], RUST if s == CREAM else LEAF)
        p.box(-1.75, 1.75, -0.5, 0, 0, 0.12, CONC, skip="bd")
        # ป้ายไม้คว่ำหน้า ลายครกบดยา (ไม่มีอักษร)
        with p.at(0, -0.1, 3.0, rx=-12):
            p.box(-1.5, 1.5, -0.1, 0, 0, 0.62, WOODD, skip="b")
            stroke(p, [(-1.42, 0.08), (1.42, 0.08), (1.42, 0.54), (-1.42, 0.54)], 0.05, BRASS, -0.12, closed=True)
            p.poly([(x, -0.12, z) for x, z in [(-0.24, 0.12), (0.24, 0.12), (0.34, 0.42), (-0.34, 0.42)]], BRASS)
            stroke(p, [(0.05, 0.42), (0.28, 0.56)], 0.09, BRASS, -0.13)
            for sx in (-1, 1):
                kite(p, (sx * 0.62, -0.12, 0.2), (sx, 0, 0.35), (0, -1, 0), 0.6, 0.26, BRASS)
        # ชั้นบนไม้
        p.box(-2, 2, -0.95, 0, 3.7, 3.86, WOOD, skip="b", cb=0.7)
        n = 10
        for i in range(n):
            x0 = -1.78 + 3.56 * i / n
            p.rect(x0, x0 + 3.56 / n, 3.86, eave, WOOD if i % 2 else WALL, 0.0)
        for x0, x1, on in ((-1.4, -0.2, True), (0.2, 1.4, False)):
            pane(p, x0, x1, 3.95, 5.75, WARM if on else GLASS, -0.03, 1, 2, 0.07, WOODD, curtain=0.35 if on else 0)
            p.rect(x0, x1, 5.95, 6.4, WARM, -0.03, 0.6)
            for i in range(5):
                x = x0 + (x1 - x0) * (i + 0.5) / 5
                stroke(p, [(x - 0.12, 6.17), (x, 6.38), (x + 0.12, 6.17), (x, 5.97)], 0.035, WOODD, -0.06, closed=True)
            stroke(p, [(x0, 3.9), (x0, 6.45), (x1, 6.45), (x1, 3.9)], 0.1, TRIM, -0.07)
            with p.at(x0 - 0.02 if on else x1 + 0.02, -0.06, 3.95, rz=(50 if on else -50)):
                a, b = (-0.42, 0) if on else (0, 0.42)
                p.box(a, b, -0.05, 0, 0, 1.8, ACC, skip="bd")
                p.rect(a + 0.06, b - 0.06, 0.12, 0.8, WOODD, -0.06)
                p.rect(a + 0.06, b - 0.06, 0.95, 1.65, WOODD, -0.06)
        lit(p, -0.8, 5.0, pw=1.1)
        # ระเบียง ราว เสา โคม
        for x in (-1.9, 0, 1.9):
            p.box(x - 0.07, x + 0.07, -0.95, -0.81, 3.86, 7.0, WOODD, skip="td")
        p.box(-1.95, 1.95, -0.96, -0.86, 4.72, 4.82, WOOD, skip="lr")
        for i in range(12):
            x = -1.72 + i * 0.313
            p.rect(x - 0.05, x + 0.05, 3.86, 4.72, WOOD, -0.92, 0.85)
        for i, x in enumerate((-1.3, -0.45, 0.45, 1.3)):
            lantern(p, x, -1.15, 6.3, 0.25, rng=3.0, pw=0.6)


@piece("shop_f", row="plum", budget=900, amb=(0.62, 0.61, 0.75), aod=1.2, fade=(4, 16, 0.8), box=[2, 6], light={"color": "#ff6ad0", "z": 3.0, "y": -7.3, "range": 10}, sign=[1.75, -6.1, 5.2])
def shop_f(p):
    """ตึกโค้งเดโค 5 ชั้น: มุขครึ่งวงกลมคาดหน้าต่างยาว ครีบป้ายสูงพ้นหลังคา ช่องหน้าต่างกลม มาร์คีหลอดไฟ"""
    zs = [0, 3.9, 6.75, 9.6, 12.45, 15.1]
    shell(p, zs, 15.5)
    rear(p, zs, seed=1)
    with p.at(0, -6, 0):
        p.wall(-2, 2, 0, 3.9, WALL2, [(-1.3, 1.3, 0.12, 2.7)])
        room(p, -1.3, 1.3, 0.12, 2.7, 1.8, NEONA, 0.8, shelves=0, col=L_PINK)
        for x in (-0.65, 0.65):                                    # ตู้เกมสองตู้ในร้าน
            p.box(x - 0.34, x + 0.34, 0.9, 1.5, 0.12, 1.75, RUBBER, skip="bd")
            p.rect(x - 0.27, x + 0.27, 0.95, 1.5, NEONB if x < 0 else NEONC, 0.88, [0.5, 0.9, 0.6, 1.0])
            p.poly([(x - 0.3, 0.6, 0.82), (x + 0.3, 0.6, 0.82), (x + 0.3, 0.9, 0.92), (x - 0.3, 0.9, 0.92)], IRON)
        for sx in (-1, 1):                                          # ตู้โชว์ข้างประตู
            x0, x1 = sorted((sx * 1.42, sx * 1.88))
            p.rect(x0, x1, 0.8, 2.5, NEONB, -0.03, [0.25, 0.25, 0.6, 0.6])
            stroke(p, [(x0, 0.8), (x1, 0.8), (x1, 2.5), (x0, 2.5)], 0.07, BRASS, -0.05, closed=True)
            stroke(p, [((x0 + x1) / 2, 1.0), ((x0 + x1) / 2, 2.3)], 0.12, NEONC if sx < 0 else NEONA, -0.045, c=0.7)
        # มาร์คี
        m = [(-1.95, 0), (-1.95, -0.9), (-1.2, -1.45), (1.2, -1.45), (1.95, -0.9), (1.95, 0)]
        for i in range(5):
            a, b = m[i], m[i + 1]
            p.poly([(*a, 2.95), (*b, 2.95), (*b, 3.45), (*a, 3.45)], ACC)
            p.poly([(*a, 3.45), (*b, 3.45), (*b, 3.58), (*a, 3.58)], BRASS)
            p.poly([(*a, 2.84), (*b, 2.84), (*b, 2.95), (*a, 2.95)], NEONA, 0.9)
        p.poly([(x, y, 3.58) for x, y in m], CONC2)
        p.poly([(x, y, 2.84) for x, y in reversed(m)], NEONA, 0.28)
        for i in range(7):
            octa(p, -1.05 + i * 0.35, -1.5, 3.2, 0.07, BULB, seg=4)
        p.glow(0, -2.0, 3.0, L_PINK, 4.0, 0.9)
        p.glow(0, -0.6, 2.5, L_PINK, 3.4, 0.9)
        # ผนังบน + มุขโค้ง
        p.grid(-2, 2, 3.9, 15.5, 2, 3, WALL)
        R, d, n, xc = 1.15, 0.95, 6, 0.32
        pts = [(xc - R * math.cos(math.pi * i / n), -d * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for k in range(4):
            z = zs[k + 1]
            for a, b, s, c0, c1 in ((z - 0.05 if k else 3.9, z + 0.85, WALL, 0.8, 1), (z + 0.85, z + 0.98, TRIM, 1, 1), (z + 0.98, z + 2.3, None, 0, 0), (z + 2.3, z + 2.43, TRIM, 1, 1), (z + 2.43, z + 2.80, WALL, 1, 0.9)):
                for i in range(n):
                    q = [(*pts[i], a), (*pts[i + 1], a), (*pts[i + 1], b), (*pts[i], b)]
                    if s is None:
                        on = (i + k * 2) % 5 not in (0, 3) if k != 2 else False
                        p.poly(q, WARM if on else GLASS, [0.6, 0.6, 0.95, 0.95] if on else 1.0)
                    else:
                        p.poly(q, s, [c0, c0, c1, c1])
            if k != 2:
                lit(p, xc, z + 1.6, r=3.0, pw=0.7, y=-1.3)
        p.poly([(x, y, 15.25) for x, y in pts], TRIM)
        # หน้าต่างกลม + ท่อ
        for k in (0, 1, 3):
            z = zs[k + 1] + 1.65
            p.poly([(q[0], -0.03, q[1]) for q in circle(1.69, z, 0.2, 8)], WARM if k != 1 else GLASS, 0.9)
            stroke(p, circle(1.69, z, 0.24, 8), 0.09, TRIM, -0.06, closed=True)
        # ครีบป้ายสูง
        p.box(-1.95, -1.55, -0.85, 0.25, 3.9, 17.0, ACC, skip="d")
        for sx, x in ((-1, -1.96), (1, -1.54)):
            for i in range(3):
                y0 = -0.7 + i * 0.22
                q = [(x, y0 + 0.1, 4.6 + i * 0.5), (x, y0, 4.6 + i * 0.5), (x, y0, 16.6 - i * 0.6), (x, y0 + 0.1, 16.6 - i * 0.6)]
                p.poly(q if sx < 0 else q[::-1], NEONA if i % 2 == 0 else NEONB, 0.9)
        p.rect(-1.80, -1.70, 4.3, 16.8, NEONA, -0.87)
        for z in (5, 8, 11, 14):
            p.glow(-1.75, -1.5, z, L_PINK, 3.2, 0.55)
        aircon(p, -1.05, 4.3)
        aircon(p, -1.05, 10.0)
    tank(p, 0.9, -1.2, 15.1)
    p.box(-1.7, 1.0, 1.4, 4.8, 15.1, 17.2, WALL2, skip="d")
    p.box(-1.85, 1.15, 1.2, 5.0, 17.2, 17.32, CONC, skip="d")
    pane(p, -0.4, 0.4, 15.2, 16.9, IRON, 1.38, 0, 1, c=0.8)


def win(p, x, z, w, h, on=True, slot=None, mv=1, mh=0, sill=True, hood=False, col=L_WARM, y=0.0, **kw):
    """หน้าต่างแปะผนังพร้อมขอบล่าง/กันแดด (~8-18 tris)"""
    sl = (slot if slot is not None else WARM) if on else GLASS
    pane(p, x - w / 2, x + w / 2, z, z + h, sl, y - 0.03, mv, mh, 0.06, WOODD, **kw)
    if sill:
        ledge(p, x - w / 2 - 0.1, x + w / 2 + 0.1, z - 0.12, 0.12, 0.16, TRIM, y=y)
    if hood:
        ledge(p, x - w / 2 - 0.12, x + w / 2 + 0.12, z + h + 0.05, 0.1, 0.34, TRIM, y=y)
    if on:
        lit(p, x, z + h * 0.5, col, y=y - 0.7)


@piece("shop_corner", row="slate", budget=900, amb=(0.60, 0.61, 0.73), aod=1.2, fade=(4, 16, 0.8), box=[2, 6], light={"color": "#ffb45e", "z": 2.7, "x": 2.2, "y": -6.2, "range": 10}, sign=[-1.75, -6.1, 4.4], faces=["-y", "+x"])
def shop_corner(p):
    """ตึกหัวมุม 4 ชั้น เปิดสองด้าน (−Y และ +X) มุมตัดเป็นมุขกระจกแปดเหลี่ยมไล่ขึ้นไปเป็นโดมโคมไฟ"""
    zs = [0, 3.8, 6.95, 10.0, 13.05]
    H, th = 13.7, 0.16
    shell(p, zs, H, roofc=0.0, sides=(-1,), par_front=False, back=True)
    rear(p, zs, seed=1)
    # ดาดฟ้ามุมตัด + ขอบกันตก
    o = [(-2, -6), (0.7, -6), (2, -4.7), (2, 6), (-2, 6)]
    q = [(-1.84, -5.84), (0.63, -5.84), (1.84, -4.63), (1.84, 5.84), (-1.84, 5.84)]
    p.poly([(*v, zs[-1] + 0.01) for v in q], CONC2, 0.9)
    for i in range(3):
        p.poly([(*o[i], H), (*o[i + 1], H), (*q[i + 1], H), (*q[i], H)], CONC)
        p.poly([(*q[i], H), (*q[i + 1], H), (*q[i + 1], zs[-1]), (*q[i], zs[-1])], WALL2, 0.8)
    # ----- ด้านหน้า −Y (กว้าง 2.7)
    with p.at(0, -6, 0):
        p.wall(-2, 0.7, 0, 3.8, WALL2, [(-1.7, 0.45, 0.12, 2.8)])
        room(p, -1.7, 0.45, 0.12, 2.8, 1.5, goods=6, shelves=2)
        p.box(-1.5, -0.2, -0.12, 0.35, 0.12, 0.92, WOOD, skip="bd", t=WOODL)
        awning(p, -1.95, 0.62, 3.45, 2.95, 1.25, 5, sides=False)
        p.grid(-2, 0.7, 3.8, H, 1, 3, WALL)
        for k in range(3):
            z = zs[k + 1]
            ledge(p, -2, 0.7, z - 0.1, 0.18, 0.14, TRIM)
            win(p, -1.15, z + 0.95, 0.95, 1.45, k != 1, mh=1, hood=k == 2, deco="cat" if k == 2 else "")
        win(p, 0.12, zs[1] + 0.95, 0.7, 1.45, False, mv=0)
        win(p, 0.12, zs[2] + 0.95, 0.7, 1.45, True, k=0.7)
        aircon(p, 0.12, zs[3] + 0.4)
        ledge(p, -2, 0.7, H - 0.16, 0.16, 0.2, TRIM)
    # ----- ด้านยาว +X (ยาว 10.7)  ท้องถิ่น x = ทิศ +Y โลก
    with p.at(2, 0, 0, rz=90):
        p.wall(-4.7, 6, 0, 3.8, WALL2, [(-0.9, 2.1, 0.12, 2.8)])
        room(p, -0.9, 2.1, 0.12, 2.8, 1.4, COOL, 0.85, goods=8, shelves=2, col=L_COOL)
        awning(p, -1.1, 2.3, 3.45, 2.95, 1.25, 5, ACC2, ACC, sides=False)
        shutter(p, -4.1, -1.5, 0.12, 2.8, 6, ZINC, -0.02, 0.05, 0.9)
        shutter(p, 2.9, 5.5, 0.12, 2.8, 6, ACC, -0.02, 0.05, 0.9)
        ledge(p, -4.2, -1.4, 2.8, 0.28, 0.25, ZINC, c=0.8)
        p.grid(-4.7, 6, 3.8, H, 4, 3, WALL)
        for k in range(3):
            z = zs[k + 1]
            ledge(p, -4.7, 6, z - 0.1, 0.18, 0.14, TRIM)
            for i, x in enumerate((-3.4, -0.8, 1.9, 4.6)):
                on = (i * 2 + k * 3) % 5 in (0, 3)
                win(p, x, z + 0.95, 1.25, 1.4, on, mv=1 if on else 0, curtain=0.35 if on and i % 2 else 0, k=0.8 if i % 2 else 1.0)
        aircon(p, -2.1, zs[1] + 1.0)
        ledge(p, -4.7, 6, H - 0.16, 0.16, 0.2, TRIM)
    # ----- มุมตัด: ทางเข้า + มุขกระจก
    w = 1.3 * math.sqrt(2) / 2
    with p.at(1.35, -5.35, 0, rz=45):
        p.wall(-w, w, 0, 3.8, WALL2, [(-0.55, 0.55, 0.24, 2.75)])
        p.reveal(-0.55, 0.55, 0.24, 2.75, 0, 0.3, WOODD)
        pane(p, -0.55, 0.55, 0.24, 2.75, WARM, 0.28, 1, 1, 0.09, WOOD)
        p.box(-0.72, 0.72, -0.35, 0, 0, 0.24, CONC, skip="bd")
        p.glow(0, -0.9, 2.6, L_WARM, 3.6, 1.0)
        v = [(-w, 0.0), (-0.62, -0.62), (0.62, -0.62), (w, 0.0)]
        p.poly([(x, y, 3.8) for x, y in reversed(v)], TRIM, 0.7)
        for k in range(3):
            z = zs[k + 1]
            for i in range(3):
                a, b = v[i], v[i + 1]
                for u, t, s in ((z - 0.0, z + 0.8, WALL), (z + 0.8, z + 2.45, None), (z + 2.45, z + (3.15 if k == 0 else 3.05), TRIM)):
                    f = [(*a, u), (*b, u), (*b, t), (*a, t)]
                    if s is None:
                        on = (i + k) % 3 != 1
                        p.poly(f, WARM if on else GLASS, [0.3, 0.3, 0.92, 0.92] if on else 1.0)
                    else:
                        p.poly(f, s)
            p.glow(0, -1.3, z + 1.7, L_WARM, 3.0, 0.7)
        top = zs[-1] + 0.0
        for i in range(3):
            a, b = v[i], v[i + 1]
            p.poly([(*a, top), (*b, top), (*b, top + 0.9), (*a, top + 0.9)], TRIM)
        p.lathe([(1.08, 0.88), (0.82, 1.5), (0.30, 1.85)], ACC, 8, (0, 0.2, top), angle=30, ph=22.5)
        p.lathe([(0.26, 1.85), (0.26, 2.3)], BULB, 5, (0, 0.2, top), caps=(False, False), c=[0.6, 1.0])
        p.lathe([(0.40, 2.28), (0.0, 2.75)], ACC, 5, (0, 0.2, top), caps=(True, False), angle=30)
        p.glow(0, -0.6, top + 2.2, L_BULB, 3.0, 0.8)
    tank(p, -0.7, 2.6, zs[-1])
    with p.at(0.4, -1.0, zs[-1]):
        shed(p, -1.2, 1.2, -1.2, 1.2, 0, 2.135, 2.51, WALL2)
        tin(p, -1.4, 1.4, 2.55, 2.1, 2.9, 4, RUST, y=1.45, lip=0.08)


def jagwall(p, sg, prof, th=0.2, slot=WALL2, inner=WALL, edge=CONC, hw=2.0, front=True):
    """ผนังข้างตึกพัง: ผิวนอกเรียบที่ x=±2 ผิวในมองเห็นห้อง ขอบบนหยัก  prof = [(y, z)] เริ่มจากมุมล่างหน้า->ล่างหลัง->ไล่ขอบบนกลับมาหน้า"""
    a, b = sg * hw, sg * (hw - th)
    q = [(a, y, z) for y, z in prof]
    p.poly(q if sg > 0 else q[::-1], slot)
    q = [(b, y, z) for y, z in prof]
    p.poly(q[::-1] if sg > 0 else q, inner, 0.8)
    n = len(prof)
    for i in range(2, n if front else n - 1):                       # ขอบหลัง (i=1) ชนผนังหลังตึกพอดี ไม่ต้องสร้าง
        (ya, za), (yb, zb) = prof[i], prof[(i + 1) % n]
        q = [(a, ya, za), (a, yb, zb), (b, yb, zb), (b, ya, za)]
        p.poly(q[::-1] if sg > 0 else q, edge)


def slabjag(p, pts, z, th=0.24, top=CONC, edge=CONC2, c=1.0, full=False):
    """พื้นชั้นที่แตก: ผิวบน ผิวล่าง ขอบแตก  pts = [(x, y)] ทวนเข็มจากบน"""
    p.poly([(x, y, z) for x, y in pts], top, c)
    p.poly([(x, y, z - th) for x, y in reversed(pts)], CONC2, 0.75)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        if not full and (abs(a[0]) > 1.7 and abs(b[0]) > 1.7 and a[0] * b[0] > 0 or (a[1] > 5.7 and b[1] > 5.7)):
            continue
        p.poly([(*a, z - th), (*b, z - th), (*b, z), (*a, z)], edge)


@piece("ruin_a", row="rose", budget=900, amb=(0.56, 0.55, 0.70), aod=1.3, fade=(3, 13, 0.85), box=[2, 6], light={"color": "#a65cff", "z": 5.0, "y": -6.4, "range": 10})
def ruin_a(p):
    """ตึกแถวขาดเฉียง: มุมขวาบนหายไปทั้งซีก ผลึกม่วงแทงทะลุหน้าตึกชั้นสอง เหล็กเส้นงอ แอร์ห้อยต่องแต่ง"""
    r = p.rng
    jagwall(p, -1, [(-6, 0), (6, 0), (6, 11.2), (4.2, 11.7), (3.1, 10.6), (1.0, 11.9), (-1.4, 11.0), (-3.0, 12.1), (-4.6, 11.3), (-6, 11.9)], front=False)
    jagwall(p, 1, [(-6, 0), (6, 0), (6, 9.4), (4.4, 8.7), (3.2, 9.6), (1.4, 7.6), (-0.4, 7.9), (-1.8, 5.9), (-3.4, 6.3), (-4.6, 4.7), (-6, 4.3)], front=False)
    with p.at(0, 6, 0, rz=180):
        o = [(-2, 0), (2, 0), (2, 11.2), (1.2, 10.3), (0.4, 10.9), (-0.5, 9.4), (-1.3, 10.1), (-2, 9.4)]
        p.prism(o, 0, 0.2, WALL2, edge=CONC, front=True, skip=(0, 1, 7))
        p.poly([(x, 0.2, z) for x, z in reversed(o)], WALL, 0.7)
        pane(p, 0.3, 1.3, 4.8, 6.0, GLASS, -0.03, 1, 0, 0.06, IRON)
    # พื้นแต่ละชั้น
    slabjag(p, [(-1.8, -5.9), (1.8, -5.9), (1.8, 5.8), (-1.8, 5.8)], 3.6)
    slabjag(p, [(-1.8, -5.9), (0.7, -5.9), (0.35, -4.9), (1.0, -4.0), (0.6, -2.7), (1.8, -1.6), (1.8, 5.8), (-1.8, 5.8)], 6.7)
    slabjag(p, [(-1.8, -5.8), (-0.7, -5.8), (-1.0, -4.6), (-0.3, -3.4), (-0.7, -2.0), (0.6, -0.5), (0.3, 1.6), (1.8, 2.8), (1.8, 5.8), (-1.8, 5.8)], 9.7, full=True)
    # หน้าตึก
    with p.at(0, -6, 0):
        p.wall(-2, 2, 0, 3.6, WALL, [(-1.6, 1.55, 0.1, 2.85)])
        p.reveal(-1.6, 1.55, 0.1, 2.85, 0, 0.3, WALL2)
        shutter(p, -1.6, 0.4, 0.1, 2.85, 7, ZINC, 0.12, 0.06, 0.85)
        # ม้วนเหล็กฉีกเปิด
        for i, (u, v, k) in enumerate(((0.4, 0.95, 0.5), (0.95, 1.5, 0.15))):
            p.poly([(u, 0.12 - k * 0.3, 0.9 + i * 0.5), (v, 0.1 + k * 0.5, 1.3 + i * 0.45), (v, 0.12, 2.85), (u, 0.12, 2.85)], ZINC, 0.7, two=True)
        p.rect(-1.6, 1.55, 0.1, 2.85, RUBBER, 0.35, 0.6)
        o = [(-2, 3.6), (2, 3.6), (2, 4.3), (1.45, 4.9), (1.62, 5.5), (0.95, 6.2), (0.75, 7.4), (0.05, 7.7), (-0.15, 8.9), (-0.75, 9.5), (-0.7, 10.6), (-1.3, 11.3), (-2, 11.9)]
        # หน้าต่างซ้ายยังอยู่ (เจาะเป็นแผ่นแปะ) ช่องกลางถูกผลึกแทง
        p.prism(o, 0, 0.22, WALL, edge=CONC, back=True, skip=(0, 1, 12))
        ledge(p, -2, 2, 3.55, 0.2, 0.18, TRIM)
        for z, on in ((4.7, 0), (7.6, 1), (9.85, 0)):
            pane(p, -1.72, -0.95, z, z + 1.25, WARM if on else GLASS, -0.03, 1, 0, 0.06, WOODD, k=0.55, deco="blind" if on else "")
            ledge(p, -1.82, -0.85, z - 0.12, 0.12, 0.18, TRIM, "lr")
            if on:
                lit(p, -1.3, z + 0.6, pw=0.6)
        p.poly([(x, -0.02, z) for x, z in [(-0.75, 4.3), (0.2, 4.0), (0.9, 4.5), (0.72, 5.6), (0.1, 6.3), (-0.55, 5.8), (-0.9, 5.1)]], RUBBER, 0.5)
        for a, b in (((0.2, 4.0), (0.6, 3.62)), ((-0.9, 5.1), (-1.3, 5.7)), ((0.1, 6.3), (-0.25, 7.2)), ((0.9, 4.5), (1.5, 4.35))):
            stroke(p, [a, ((a[0] + b[0]) / 2 + 0.1, (a[1] + b[1]) / 2), b], 0.06, RIFT, -0.05, c=0.8)
        # กันสาดพับ
        with p.at(0.3, 0, 0, ry=9):
            tin(p, -1.9, 1.3, 3.5, 2.7, 1.3, 5, RUST, lip=0.08)
        # แอร์ห้อย
        cable(p, (1.05, 0.05, 6.1), (1.3, -0.42, 4.15), 0.0, 2, 0.02)
        with p.at(1.3, -0.3, 3.5, ry=24):
            aircon(p, 0, 0, 0.1)
    # ผลึก
    for b, d, L, rr, e in (((0.05, -4.9, 3.7), (0.10, -0.80, 0.85), 4.4, 0.62, 0.05), ((-0.35, -5.2, 4.2), (-0.35, -0.95, 0.75), 2.7, 0.36, 0.04), ((0.45, -5.2, 4.0), (0.42, -1.0, 0.40), 2.5, 0.32, 0.04), ((0.05, -5.5, 4.0), (-0.12, -1.0, 0.12), 1.7, 0.26, 0), ((0.35, -3.4, 3.6), (0.10, -0.12, 1.0), 6.6, 0.62, 0.05), ((1.0, -2.2, 3.6), (0.12, 0.1, 1.0), 3.6, 0.40, 0.04), ((-0.5, -2.6, 6.7), (-0.12, -0.2, 1.0), 2.8, 0.36, 0.04), ((0.4, -0.6, 9.7), (0.05, -0.3, 1.0), 1.8, 0.28, 0)):
        crystal(p, b, d, L, rr, edge=e)
    p.glow(0.1, -6.6, 5.2, L_RIFT, 5.0, 1.2)
    p.glow(0.6, -3.6, 5.6, L_RIFT, 5.0, 1.2)
    p.glow(0.2, -3.4, 8.4, L_RIFT, 4.0, 0.8)
    # เหล็กเส้น
    for a, m, b in (((0.6, -5.8, 6.6), (1.1, -6.3, 6.7), (1.25, -6.5, 6.35)), ((1.0, -4.0, 6.6), (1.6, -4.3, 6.75), (1.9, -4.4, 6.5)), ((-0.7, -5.7, 9.6), (-0.2, -6.1, 9.8), (0.05, -6.2, 9.5)), ((-0.3, -3.4, 9.6), (0.4, -3.6, 9.8), (0.7, -3.7, 9.55)), ((0.5, -0.5, 9.6), (1.1, -0.9, 9.8), (1.3, -1.1, 9.5))):
        rebar(p, [a, m, b], 0.03)
    cable(p, (-1.7, -6.2, 10.3), (0.7, -6.15, 7.2), 1.1, 5, 0.03)     # สายไฟขาดห้อย
    cable(p, (0.7, -6.15, 7.2), (1.0, -6.4, 5.0), 0.0, 2, 0.03)
    # ของในห้องที่ค้างบนพื้นแตก
    p.box(-1.75, -0.75, -4.2, -2.4, 9.7, 10.15, WOODD, skip="bdl")
    p.box(-1.75, -0.78, -4.15, -2.4, 10.15, 10.32, CREAM, skip="bdl")
    p.box(1.0, 1.75, 0.2, 0.9, 6.7, 8.4, WOOD, skip="d")
    p.rect(1.05, 1.7, 7.0, 7.05, WOODD, 0.19)
    p.rect(1.05, 1.7, 7.6, 7.65, WOODD, 0.19)
    # เศษหน้าตึก
    for x, y, sx, sy, sz in ((1.5, -6.9, 0.9, 0.7, 0.5), (0.6, -7.2, 0.6, 0.5, 0.35), (1.9, -7.5, 0.45, 0.4, 0.3), (1.05, -6.5, 0.7, 0.5, 0.8), (-0.1, -6.9, 0.4, 0.4, 0.25)):
        shard(p, (x - 0.15, y, sz * 0.36), (sx, sy, sz), WALL if sx > 0.6 else CONC, rot=(r.uniform(-12, 12), r.uniform(-12, 12), r.uniform(0, 90)), skip_bottom=True)


@piece("ruin_b", row="ochre", budget=900, amb=(0.56, 0.55, 0.70), aod=1.3, fade=(3, 12, 0.85), box=[2, 6], light={"color": "#a65cff", "z": 4.0, "y": -5.0, "range": 11})
def ruin_b(p):
    """ตึกแถวหน้าหาย: ผนังหน้าถล่มลงมากอง เห็นห้องแต่ละชั้นเหมือนบ้านตุ๊กตา ผลึกยักษ์แทงจากพื้นทะลุหลังคา ไฟห้องหนึ่งยังติด"""
    r = p.rng
    jagwall(p, -1, [(-6, 0), (6, 0), (6, 10.4), (3.8, 10.4), (2.4, 9.4), (0.2, 9.9), (-1.8, 8.2), (-3.2, 8.6), (-4.4, 6.6), (-5.2, 6.9), (-5.7, 3.8), (-6, 2.2)], slot=WALL2)
    jagwall(p, 1, [(-6, 0), (6, 0), (6, 10.4), (4.6, 10.4), (3.0, 10.9), (1.2, 9.3), (-1.0, 9.8), (-2.6, 8.9), (-4.0, 9.5), (-5.0, 8.1), (-5.6, 5.4), (-6, 4.4)], slot=WALL2)
    with p.at(0, 6, 0, rz=180):
        p.box(-2, 2, 0, 0.2, 0, 10.4, WALL2, skip="dlr", t=CONC)
        pane(p, -1.2, -0.2, 4.6, 5.8, GLASS, -0.03, 1, 0, 0.06, IRON)
        p.box(1.2, 1.38, -0.15, 0, 0, 9.6, ZINC, skip="btd", c=0.8)
    zs = [3.5, 6.6, 9.6]
    fl = [[(-1.8, -5.4), (-0.9, -5.0), (-0.2, -5.5), (0.7, -4.9), (1.8, -5.6)], [(-1.8, -4.2), (-1.0, -3.6), (-0.3, -4.3), (0.6, -3.3), (1.2, -4.0), (1.8, -4.8)], [(-1.8, -1.2), (-0.8, -0.4), (0.2, -1.4), (0.9, -0.2), (1.8, -2.2)]]
    for z, f in zip(zs, fl):
        slabjag(p, f + [(1.8, 5.8), (-1.8, 5.8)], z, 0.26, WOOD if z < 9 else CONC2, CONC, full=z > 9)
        for i in (1, 2, 3):
            x, y = f[i]
            rebar(p, [(x, y + 0.1, z - 0.13), (x + r.uniform(-0.2, 0.2), y - 0.5, z - 0.05), (x + r.uniform(-0.35, 0.35), y - 0.75, z - r.uniform(0.2, 0.5))], 0.03)
    # ห้องด้านใน: ผนังกั้นหลังห้อง
    for i, (z0, z1) in enumerate(((0, 3.24), (3.5, 6.34), (6.6, 9.34))):
        on = i == 1
        y = -1.2 + i * 1.0
        p.rect(-1.8, 1.8, z0, z1, WALL if i != 1 else WARM, y, [0.10, 0.10, 0.42, 0.42] if on else 0.7)
        if on:
            for x, sg in ((-1.79, 1), (1.79, -1)):                 # ผนังห้องที่ไฟยังติด
                q = [(x, y - 2.6, z0), (x, y, z0), (x, y, z1), (x, y - 2.6, z1)]
                p.poly(q if sg > 0 else q[::-1], WARM, [0.03, 0.08, 0.34, 0.12] if sg > 0 else [0.12, 0.34, 0.08, 0.03])
    bulb(p, -0.75, -3.0, 5.5, 0.12, drop=0.82, rng=4.2, pw=1.4)
    p.box(0.55, 1.75, -3.2, -1.3, 3.5, 3.85, WOODD, skip="bd")      # เตียง ตู้ รูป โต๊ะ
    p.box(0.58, 1.75, -3.2, -1.35, 3.85, 4.05, CREAM, skip="bd")
    p.box(0.7, 1.6, -1.75, -1.35, 4.05, 4.2, RED, skip="bd")
    p.box(-1.75, -0.95, -1.85, -1.25, 3.5, 5.35, WOOD, skip="bd")
    p.rect(-1.38, -1.33, 3.6, 5.25, WOODD, -1.87)
    p.rect(-0.45, 0.25, 4.75, 5.35, WOODD, -1.23)
    p.rect(-0.38, 0.18, 4.82, 5.28, ACC2, -1.25)
    p.box(-1.4, -0.4, -1.4, -0.4, 7.25, 7.33, WOOD)                 # โต๊ะเอียงชั้นสาม
    p.box(-1.0, -0.8, -1.0, -0.8, 6.6, 7.25, WOODD, skip="dt")
    pane(p, 0.5, 1.3, 0.05, 2.2, WOODD, -1.23, 0, 1, c=0.8)
    # ผลึกยักษ์
    crystal(p, (0.80, -3.0, 0), (0.02, -0.10, 1.0), 12.4, 0.78, 6, tip=0.24, edge=0.06)
    crystal(p, (-0.05, -3.6, 0), (-0.13, -0.26, 1.0), 6.9, 0.46, 5, edge=0.05)
    crystal(p, (1.15, -3.9, 0), (0.04, -0.36, 1.0), 5.2, 0.42, 5, edge=0.04)
    crystal(p, (-0.3, -4.8, 0), (-0.30, -0.95, 1.0), 3.4, 0.34, 5, edge=0.03)
    crystal(p, (0.7, -4.9, 0), (0.28, -0.95, 0.9), 2.7, 0.28, 5, edge=0.03)
    crystal(p, (0.2, -5.2, 0.4), (-0.05, -1.0, 0.55), 1.8, 0.22, 5)
    for y, z, w in ((-4.6, 1.8, 1.0), (-4.4, 5.0, 1.0), (-4.2, 8.0, 0.9), (-3.4, 10.6, 0.7)):
        p.glow(0.6, y, z, L_RIFT, 4.6, w)
    # ดาดฟ้า: ถังน้ำเอียงจะร่วง คานหัก สายไฟห้อย
    with p.at(-0.75, 0.4, 9.75, rx=17, ry=-10):
        tank(p, 0, 0, 0, 0.6, 1.4, 0.4)
    p.box(-1.8, 1.8, 2.4, 2.65, 9.6, 10.2, CONC, skip="dlr")
    cable(p, (-1.7, -4.3, 8.6), (0.2, -4.6, 6.2), 0.9, 5, 0.03)
    cable(p, (1.7, -5.0, 7.6), (1.5, -5.7, 4.3), 0.3, 4, 0.03)
    with p.at(-1.05, -4.35, 6.62, ry=0, rx=6):                      # เก้าอี้ริมขอบพื้น
        p.box(-0.22, 0.22, -0.22, 0.22, 0.42, 0.48, RED, skip="")
        p.rect(-0.22, 0.22, 0.48, 1.0, RED, 0.22, two=True)
        for x in (-0.18, 0.18):
            for y in (-0.18, 0.18):
                p.tube([(x, y, 0), (x, y, 0.42)], 0.03, RED, 3)
    # กองซากหน้าตึก
    V = [(-2, -6.1), (-1.2, -7.2), (0.1, -7.5), (1.3, -7.2), (2, -6.2), (2, -4.2), (0.0, -3.6), (-2, -4.2)]
    apex = (0.2, -5.4, 0.95)
    for i in range(len(V)):
        a, b = V[i], V[(i + 1) % len(V)]
        p.poly([(*a, 0), (*b, 0), apex], CONC2 if i % 2 else CONC, [0.8, 0.8, 1.0])
    for x, y, z, sx, sy, sz, s in ((-1.3, -6.4, 0.3, 1.0, 0.25, 0.9, WALL), (0.9, -6.6, 0.3, 0.9, 0.7, 0.45, WALL), (-0.2, -6.6, 0.35, 0.6, 0.5, 0.4, CONC), (1.55, -5.7, 0.6, 0.6, 0.6, 0.5, CONC), (-1.5, -5.2, 0.55, 0.7, 0.5, 0.5, WALL)):
        shard(p, (x, y, z), (sx, sy, sz), s, rot=(r.uniform(-25, 25), r.uniform(-20, 20), r.uniform(0, 180)), skip_bottom=True)
    with p.at(0.1, -7.0, 0.42, rx=-62, rz=14):                      # บานหน้าต่างหล่นทับกอง
        stroke(p, [(-0.5, 0), (0.5, 0), (0.5, 1.2), (-0.5, 1.2)], 0.1, WOODD, 0, closed=True)
        stroke(p, [(0, 0), (0, 1.2)], 0.07, WOODD, 0)


# ================================================================ ตึกฉากหลัง
def tower_face(p, w, z0, n, fh, bays, prob, y=0.0, mg=0.5, wh=0.58, cool=0.2, glass=GLASS, mull=0, seed=None, skip=None, strip=True):
    """แถบหน้าต่างของตึกสูงหนึ่งด้าน: กระจกมืดยาวต่อชั้น + ห้องที่เปิดไฟแบบสุ่ม"""
    r = p.rng
    bw = (w - 2 * mg) / bays
    for k in range(n):
        a = z0 + fh * k + fh * (1 - wh) * 0.55
        b = a + fh * wh
        if strip:
            p.rect(-w / 2 + mg, w / 2 - mg, a, b, glass, y - 0.04)
        run = 0
        for i in range(bays):
            if skip and skip(i, k):
                continue
            if r.random() < prob:
                x0 = -w / 2 + mg + bw * i
                kk = r.choice((1.0, 0.85, 0.6, 0.4))
                s = COOL if r.random() < cool else WARM
                p.rect(x0 + bw * 0.07, x0 + bw * 0.93, a + 0.1, b - 0.08, s, y - 0.08, [0.22 * kk, 0.22 * kk, 0.85 * kk, 0.85 * kk])
                run += 1


def sides4(p, hx, hy, fn, order=(0, 1, 2, 3)):
    """เรียก fn(i, ความกว้าง) บนระนาบหน้าตึกทั้งสี่ด้าน (0 หน้า 1 ขวา 2 หลัง 3 ซ้าย)"""
    for i in order:
        x, y, rz, w = ((0, -hy, 0, 2 * hx), (hx, 0, 90, 2 * hy), (0, hy, 180, 2 * hx), (-hx, 0, -90, 2 * hy))[i]
        with p.at(x, y, 0, rz=rz):
            fn(i, w)


@piece("condo_a", row="slate", budget=900, amb=(0.58, 0.58, 0.70), aod=3.0, fade=(6, 38, 0.72), box=[7, 7])
def condo_a(p):
    """คอนโดระเบียงสลับ 38 ม.: ฐานจอดรถบานเกล็ด ระเบียงแบ่งซ้ายขวาเยื้องกันทุกชั้น หลังคากรอบคานและถังน้ำ"""
    Z, n, fh = 7.0, 10, 2.85
    top = Z + n * fh
    # ฐาน
    def base(i, w):
        p.rect(-7, 7, 0, 3.4, WALL2)
        p.rect(-7, 7, 3.4, Z, WALL2, 0.25)
        for k in range(4):
            z = 3.7 + k * 0.82
            p.poly([(-6.8, -0.05, z), (6.8, -0.05, z), (6.8, 0.2, z + 0.42), (-6.8, 0.2, z + 0.42)], CONC, 0.9)
        if i == 0:
            p.rect(-2.6, 2.6, 0.1, 3.0, WARM, -0.05, [0.2, 0.2, 0.75, 0.75])
            for x in (-1.3, 0, 1.3):
                p.rect(x - 0.06, x + 0.06, 0.1, 3.0, IRON, -0.09)
            p.box(-3.4, 3.4, -2.2, 0, 3.1, 3.4, TRIM, skip="b")
            p.rect(-3.3, 3.3, 3.12, 3.38, NEONB, -2.24, 0.75)
            for sx in (-1, 1):
                p.box(sx * 3.1 - 0.15, sx * 3.1 + 0.15, -2.1, -1.8, 0, 3.1, TRIM, skip="btd")
            p.glow(0, -1.4, 2.6, L_WARM, 7, 1.0)
            p.glow(0, -3.0, 3.6, L_TEAL, 5, 0.5)
        elif i == 1:
            shutter(p, -5.5, -1.5, 0.1, 2.9, 5, ZINC, -0.03, 0.1)
    sides4(p, 7, 7, base)
    for a, b, c, d in ((-7, 7, -7, -6), (-7, 7, 6, 7), (-7, -6, -6, 6), (6, 7, -6, 6)):
        p.flat(a, b, c, d, Z, CONC2)
    with p.at(0, 0, Z):
        for x, y in ((-6.4, -6.4), (6.4, -6.4)):
            rosette(p, x, y, 0, 1.6, 6, 0.9, two=False)
    # ตัวตึก
    def face(i, w):
        p.grid(-6, 6, Z, top, 1, 3, WALL)
        tower_face(p, w, Z, n, fh, 4, 0.36, mg=0.5, skip=(lambda b, k: (b in (0, 1)) == (k % 2 == 0)) if i in (0, 2) else None)
        if i in (0, 2):
            for k in range(n):
                z = Z + fh * k
                x0, x1 = (-5.7, -0.4) if k % 2 == 0 else (0.4, 5.7)
                s = TRIM if k % 3 else ACC
                p.box(x0, x1, -1.3, 0, z - 0.1, z + 1.0, s, skip="btlr", cb=0.7)
                for x, sg in ((x0, -1), (x1, 1)):
                    q = [(x, 0, z - 0.1), (x, -1.3, z - 0.1), (x, -1.3, z + 1.0), (x, 0, z + 1.0)]
                    p.poly(q if sg < 0 else q[::-1], s, 0.85, two=True)
                p.poly([(x1, -1.27, z), (x0, -1.27, z), (x0, -1.27, z + 1.0), (x1, -1.27, z + 1.0)], s, 0.7)
                p.flat(x0, x1, -1.28, 0, z + 0.02, CONC, 0.8)
                if p.rng.random() < 0.55:
                    p.rect(x0 + 0.6, x1 - 1.6, z + 0.9, z + 2.35, WARM if p.rng.random() < 0.75 else COOL, -0.09, [0.35, 0.35, 0.8, 0.8])
        else:
            p.box(-0.55, 0.55, -0.4, 0, Z, top + 1.4, CONC, skip="bd")
            p.rect(-0.22, 0.22, Z + 0.8, top + 0.8, COOL, -0.44, [0.16, 0.16, 0.42, 0.42])
    sides4(p, 6, 6, face)
    # หัวตึก
    p.flat(-6, 6, -6, 6, top, CONC2)
    p.box(-6.2, 6.2, -6.2, 6.2, top, top + 0.5, TRIM, t=CONC2)
    p.box(-2.6, 2.2, -1.6, 4.0, top + 0.5, 38, WALL2, skip="d")
    tank(p, 3.8, 2.2, top + 0.5, 1.0, 2.0, 0)
    tank(p, 3.8, -0.4, top + 0.5, 1.0, 2.0, 0)
    for x in (-5.6, 5.6):
        for y in (-5.6, 0):
            p.box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, top + 0.5, 37.4, TRIM, skip="td")
    p.box(-5.9, 5.9, -5.9, -5.3, 37.0, 37.4, TRIM)
    octa(p, -2.2, -1.2, 38.3, 0.28, LANT)


@piece("condo_b", row="plum", budget=900, amb=(0.58, 0.58, 0.72), aod=3.0, fade=(8, 50, 0.72), box=[7, 7], light={"color": "#a65cff", "z": 44.0, "range": 26})
def condo_b(p):
    """คอนโดสองแท่งประกบ 50 ม.: แท่งสูงครีบตั้ง แท่งเตี้ยขั้นบันได ยอดด้านขวาถูกผลึกรอยแยกกัดจนพื้นชั้นโผล่"""
    r = p.rng
    # แท่งสูงซ้าย x −7..0.6 สูง 46  แท่งขวา x 0.6..7 สูง 36 (ลึกกว่า)
    Z, fh, n1, n2 = 4.4, 3.2, 13, 9
    T1, T2 = Z + fh * n1, Z + fh * n2
    # ฐานร้านค้า
    def base(i, w):
        p.rect(-7, 7, 0, Z, WALL2)
        ledge(p, -7, 7, Z - 0.5, 0.5, 0.35, TRIM)
        if i in (0, 1):
            for k, x in enumerate((-4.7, 0, 4.7)):
                s = (WARM, NEONA, COOL)[k] if i == 0 else (GLASS, WARM, GLASS)[k]
                p.rect(x - 1.8, x + 1.8, 0.2, 3.0, s, -0.05, [0.14, 0.14, 0.6, 0.6] if s != GLASS else 1.0)
                p.rect(x - 0.06, x + 0.06, 0.2, 3.0, IRON, -0.09)
                if s != GLASS:
                    p.box(x - 2.0, x + 2.0, -1.2, 0, 3.05, 3.2, ACC, skip="b")
                    p.glow(x, -1.2, 2.4, L_WARM if s == WARM else L_PINK if s == NEONA else L_COOL, 5, 0.9)
    sides4(p, 7, 7, base)
    p.flat(-7, 7, -7, 7, Z, CONC2)
    # แท่งซ้าย
    for i, (x, y, rz, w) in enumerate(((-3.2, -6.4, 0, 7.6), (0.6, 0, 90, 12.8), (-3.2, 6.4, 180, 7.6), (-7.0, 0, -90, 12.8))):
        with p.at(x, y, 0, rz=rz):
            z0 = Z
            p.grid(-w / 2, w / 2, z0, T1, 1, 3, WALL)
            if i == 1:
                tower_face(p, w, T2, n1 - n2, fh, 4, 0.3)
                continue
            tower_face(p, w, Z, n1, fh, 3 if w < 10 else 4, 0.38)
            m = 3 if w < 10 else 2
            for k in range(m + 1):
                q = -w / 2 + w * k / m
                p.box(q - 0.16, q + 0.16, -0.7, 0, Z, T1 + 1.2, TRIM, skip="d")
    # แท่งขวา (ถอยเข้า หน้า y −5)
    for i, (x, y, rz, w) in enumerate(((3.8, -5.2, 0, 6.4), (7.0, 0.4, 90, 11.2), (3.8, 6.0, 180, 6.4))):
        with p.at(x, y, 0, rz=rz):
            o = {0: [(-w / 2, Z), (w / 2, Z), (w / 2, T2 - 3.4), (1.4, T2 - 2.2), (-0.2, T2 - 1.2), (-1.2, T2), (-w / 2, T2)],
                 1: [(-w / 2, Z), (w / 2, Z), (w / 2, T2), (0.5, T2), (-1.0, T2 - 1.0), (-3.0, T2 - 2.4), (-w / 2, T2 - 3.4)],
                 2: [(-w / 2, Z), (w / 2, Z), (w / 2, T2), (-w / 2, T2)]}[i]
            p.poly([(a, 0, b) for a, b in o], WALL)
            if i < 2:                                               # ผิวในของผนังที่แตก
                p.poly([(a, 0.25, max(b, T2 - 3.6)) for a, b in reversed(o)], WALL2)
                for (xa, za), (xb, zb) in zip(o[2:], o[3:]):
                    p.poly([(xa, 0, za), (xa, 0.25, za), (xb, 0.25, zb), (xb, 0, zb)], CONC)
            tower_face(p, w, Z, n2 - 1, fh, 2 if w < 10 else 4, 0.4)
            for k in range(n2):
                if i == 0:
                    p.box(-w / 2 + 0.3, w / 2 - 0.3, -0.9, 0, Z + fh * k - 0.12, Z + fh * k + 0.12, TRIM, skip="b")
    # พื้นชั้นที่โผล่บนแท่งขวา
    p.flat(0.6, 7.0, -5.2, 6.0, T2 - 3.55, CONC2, 0.8)
    f = [(2.6, -5.2), (3.3, -3.5), (5.2, -2.4), (5.6, -0.4), (7.0, 0.9)]
    p.poly([(0.6, -5.2, T2)] + [(*q, T2) for q in f] + [(7.0, 6.0, T2), (0.6, 6.0, T2)], CONC, 0.9)
    for q0, q1 in zip(f, f[1:]):
        p.poly([(*q0, T2 - 0.45), (*q1, T2 - 0.45), (*q1, T2), (*q0, T2)], CONC)
    # ยอดแท่งซ้าย: มุมขวาหน้าแหว่ง
    p.flat(-7, 0.6, -6.4, 6.4, T1, CONC2)
    parapet(p, -7, 0.6, -6.4, 6.4, T1, T1 + 0.9, TRIM)
    p.box(-6.4, -2.0, -1.0, 5.0, T1, T1 + 3.0, WALL2, skip="d")
    p.tube([(-5.6, 3.5, T1 + 3.0), (-5.6, 3.5, 50.0)], 0.12, IRON, 4)
    octa(p, -5.6, 3.5, 50.0, 0.3, LANT)
    # ผลึก
    for b, d, L, rr in (((4.3, -3.4, T2 - 3.6), (0.06, -0.16, 1.0), 14.0, 1.25), ((5.8, -3.9, T2 - 3.6), (0.33, -0.42, 1.0), 8.2, 0.85), ((2.8, -4.3, T2 - 3.0), (-0.12, -0.42, 1.0), 8.2, 0.8), ((5.9, -1.6, T2 - 3.6), (0.34, 0.1, 1.0), 8.4, 0.75), ((3.0, 1.0, T2 - 0.2), (-0.1, 0.2, 1.0), 6.0, 0.7), ((6.4, -4.9, T2 - 5.6), (0.55, -0.9, 0.7), 4.2, 0.5)):
        crystal(p, b, d, L, rr, edge=0.09)
    p.glow(4.0, -5.5, T2 + 3.0, L_RIFT, 13, 1.3)
    p.glow(6.0, -7.5, T2 - 5.0, L_RIFT, 10, 1.0)
    p.glow(2.4, 0, T2 + 5.0, L_RIFT, 11, 1.0)
    with p.at(3.8, -5.24, 0):
        for a in (((2.0, T2 - 4.6), (1.2, T2 - 7.5), (1.7, T2 - 10.0), (0.9, T2 - 13)), ((0.2, T2 - 1.6), (-0.6, T2 - 5.0), (-0.2, T2 - 7.4))):
            stroke(p, a, 0.16, RIFT, -0.12, c=0.7)


@piece("office_a", row="sage", budget=1500, amb=(0.58, 0.59, 0.70), aod=3.0, fade=(8, 44, 0.75), box=[10, 8])
def office_a(p):
    """ตึกสำนักงานกระจก 44 ม.: มุมตัด แผงกันแดดนอน แกนลิฟต์เรืองแสง หัวตึกกรอบป้ายลายคลื่น ลานจอดเครื่องบินเล็ก"""
    r = p.rng
    Z, fh, n = 6.0, 3.0, 11
    T = Z + fh * n
    hx, hy, c = 10.0, 8.0, 2.2
    ring = [(-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c)]
    rn = [(x * 0.90, y * 0.90) for x, y in ring]
    # โถงล่าง
    for i in range(8):
        a, b = rn[i], rn[(i + 1) % 8]
        p.poly([(*a, 0), (*b, 0), (*b, Z - 0.6), (*a, Z - 0.6)], WARM if i in (0, 1, 7) else COOL if i in (3,) else GLASS, [0.12, 0.12, 0.5, 0.5] if i in (0, 1, 3, 7) else 1.0)
    for i in range(8):
        x, y = ring[i]
        p.box(x * 0.97 - 0.4, x * 0.97 + 0.4, y * 0.97 - 0.4, y * 0.97 + 0.4, 0, Z - 0.6, TRIM, skip="td")
    for x in (-5.2, -2.6, 0, 2.6, 5.2):
        p.box(x - 0.09, x + 0.09, -hy * 0.9 - 0.12, -hy * 0.9, 0, Z - 0.6, IRON, skip="btd")
    p.poly([(*q, Z - 0.6) for q in reversed(ring)], CONC2, 0.8)
    for i in range(8):
        a, b = ring[i], ring[(i + 1) % 8]
        p.poly([(*a, Z - 0.6), (*b, Z - 0.6), (*b, Z + 0.2), (*a, Z + 0.2)], TRIM)
        p.poly([(*a, Z + 0.2), (*b, Z + 0.2), (*b, T), (*a, T)], GLASS if i % 2 == 0 else WALL2)
    for x in (-6, 0, 6):
        p.glow(x, -9.5, 4.0, L_WARM, 8, 0.8)
    p.box(-4, 4, -10.6, -8, 4.0, 4.35, ACC, skip="b")
    p.rect(-3.9, 3.9, 4.05, 4.3, NEONB, -10.64, 0.8)
    # หน้าต่างแต่ละด้าน + กันแดดนอน
    def face(i, w):
        ww = w - 2 * c
        for k in range(n):
            z = Z + fh * k
            p.box(-ww / 2, ww / 2, -0.45, 0, z + 0.05, z + 0.55, WALL, skip="b", cb=0.7)
            bays = 6 if i % 2 == 0 else 4
            bw = ww / bays
            busy = r.random() < 0.45                                   # บางชั้นเปิดไฟทั้งแถว
            slot = COOL if r.random() < 0.62 else WARM
            if busy:
                a = r.choice((0, 0, 1, 2))
                b = bays - r.choice((0, 0, 1))
                p.rect(-ww / 2 + bw * a + 0.1, -ww / 2 + bw * b - 0.1, z + 0.75, z + 2.75, slot, -0.05, [0.16, 0.16, 0.55, 0.55])
                p.rect(-ww / 2 + bw * a + 0.1, -ww / 2 + bw * b - 0.1, z + 2.5, z + 2.62, BULB, -0.07, 0.75)
            else:
                for q in range(bays):
                    if r.random() < 0.18:
                        p.rect(-ww / 2 + bw * q + 0.1, -ww / 2 + bw * (q + 1) - 0.1, z + 0.75, z + 2.7, slot, -0.05, [0.14, 0.14, 0.6, 0.6])
        for q in range(1, 6 if i % 2 == 0 else 4):
            bays = 6 if i % 2 == 0 else 4
            x = -ww / 2 + ww * q / bays
            p.rect(x - 0.07, x + 0.07, Z + 0.2, T, IRON, -0.12, 0.9)
    sides4(p, hx, hy, face)
    # มุมตัด: แกนไฟแนวตั้งสองมุมหน้า
    for x, y, rz in ((hx - c / 2, -hy + c / 2, 45), (-hx + c / 2, -hy + c / 2, -45)):
        with p.at(x, y, 0, rz=rz):
            w = c * math.sqrt(2) / 2
            p.rect(-w + 0.35, w - 0.35, Z + 0.6, T - 0.5, NEONB, -0.05, [0.10, 0.10, 0.34, 0.34])
            for k in range(1, 2 * n):
                p.rect(-w + 0.2, w - 0.2, Z + k * fh / 2 - 0.1, Z + k * fh / 2 + 0.1, WALL2, -0.09)
    # หัวตึก
    p.poly([(*q, T) for q in ring], CONC2)
    cr = [(x * 0.86, y * 0.86) for x, y in ring]
    for i in range(8):
        a, b = cr[i], cr[(i + 1) % 8]
        p.poly([(*a, T), (*b, T), (*b, T + 3.2), (*a, T + 3.2)], WALL)
        o0, o1 = ring[i], ring[(i + 1) % 8]
        p.poly([(*o0, T), (*o1, T), (*o1, T + 0.7), (*o0, T + 0.7)], TRIM)
        p.poly([(*o1, T), (*o0, T), (*o0, T + 0.7), (*o1, T + 0.7)], TRIM, 0.6)
    p.poly([(*q, T + 3.2) for q in cr], CONC2)
    with p.at(0, -hy * 0.86, T):
        for k in range(3):
            stroke(p, [(-5.6 + i * 1.4, 1.0 + k * 0.62 + 0.34 * math.sin(i * 1.25 + k * 0.9)) for i in range(9)], 0.22, (NEONB, NEONC, NEONA)[k], -0.1, c=0.85)
        p.glow(0, -2, 1.6, L_TEAL, 8, 0.6)
    p.lathe([(3.6, 0), (3.6, 0.5)], CONC, 10, (2.4, 0.8, T + 3.2), angle=30)
    p.lathe([(3.1, 0.0)] + [(2.75, 0.0)], NEONC, 10, (2.4, 0.8, T + 3.72), caps=(False, False), c=0.55, angle=10)
    p.box(1.4, 3.4, 0.66, 0.94, T + 3.705, T + 3.725, NEONC, skip="dfblr", c=0.5)
    p.box(-7.2, -3.0, -3.0, 4.2, T + 3.2, T + 4.6, WALL2, skip="d")
    p.tube([(-5.5, 0, T + 4.6), (-5.5, 0, 44.6)], 0.1, IRON, 4)
    octa(p, -5.5, 0, 44.7, 0.3, LANT)


@piece("mall", row="slate", budget=1500, amb=(0.60, 0.60, 0.72), aod=3.0, fade=(6, 20, 0.85), box=[20, 12], light={"color": "#7fe6ff", "z": 9.0, "y": -14.0, "range": 26})
def mall(p):
    """ห้างกล่องซ้อน 40×24 ม.: จอโค้งยักษ์ลายคลื่นนามธรรม โถงกระจกอุ่น ตู้โชว์ริมถนน สกายไลต์และแผงแอร์บนหลังคา"""
    r = p.rng
    H = 16.0
    # กล่องหลัก + กล่องยื่นชั้นบน
    p.box(-20, 20, -11, 12, 0, H, WALL2, skip="dtf")
    p.wall(-20, 20, 0, H, WALL2, [(-6.5, 6.5, 0.1, 6.0)], y=-11)
    p.flat(-20, 20, -11, 12, H - 0.01, CONC2)
    # โถงกลางกระจก
    p.reveal(-6.5, 6.5, 0.1, 6.0, -11, 2.6, WARM, c=0.10, ci=0.42)
    p.rect(-6.5, 6.5, 0.1, 6.0, WARM, -8.4, [0.18, 0.18, 0.62, 0.62])
    for x in (-3.9, -1.3, 1.3, 3.9):
        p.box(x - 0.14, x + 0.14, -11.1, -10.8, 0.1, 6.0, IRON, skip="btd")
    p.box(-6.5, 6.5, -11.12, -10.85, 3.1, 3.4, IRON, skip="b")
    for x, h in ((-5.2, 1.7), (-2.4, 1.6), (0.4, 1.75), (2.9, 1.65), (5.1, 1.7)):      # เงาหุ่นโชว์
        p.poly([(x - 0.24, -8.5, 0.1), (x + 0.24, -8.5, 0.1), (x + 0.30, -8.5, h * 0.62), (x + 0.10, -8.5, h * 0.82), (x + 0.12, -8.5, h), (x - 0.12, -8.5, h), (x - 0.10, -8.5, h * 0.82), (x - 0.30, -8.5, h * 0.62)], RUBBER, 0.8)
    p.box(-8.2, 8.2, -14.2, -11, 6.1, 6.6, TRIM, skip="b", cb=0.8)
    p.rect(-8.1, 8.1, 6.2, 6.5, NEONB, -14.25, 0.8)
    for i in range(6):
        p.flat(-7.4 + i * 2.6, -6.2 + i * 2.6, -13.6, -12.4, 6.08, BULB, 0.75, up=False)
    for x in (-5, 0, 5):
        p.glow(x, -12.6, 5.2, L_WARM, 9, 1.0)
    # ตู้โชว์สองข้าง
    for sx in (-1, 1):
        for i in range(3):
            x = sx * (9.3 + i * 3.9)
            s = (WARM, NEONA, COOL)[(i + (sx > 0)) % 3]
            p.rect(x - 1.6, x + 1.6, 0.5, 3.6, s, -11.06, [0.14, 0.14, 0.52, 0.52])
            for u, v, w in ((-0.9, 1.1, 0.5), (0.0, 1.7, 0.7), (0.95, 0.8, 0.45)):
                p.rect(x + u - w / 2, x + u + w / 2, 0.5, 0.5 + v, RUBBER, -11.09, 0.9)
            p.box(x - 1.75, x + 1.75, -12.1, -11, 3.7, 3.95, ACC, skip="b")
            p.glow(x, -12.4, 2.6, L_WARM if s == WARM else L_PINK if s == NEONA else L_COOL, 5.5, 0.9)
    # จอโค้งยักษ์: ริ้วคลื่นซ้อนกันกับวงกลมสองวง (ลายนามธรรมของเราเอง)
    nx, W, z0, z1 = 18, 26.0, 7.4, 16.6
    px = lambda i: -W / 2 + W * i / nx
    py = lambda i: -12.6 - 1.5 * math.cos((i / nx - 0.5) * math.pi)
    waves = [lambda u: 0.0, lambda u: 0.13 + 0.07 * math.sin(u * 8.2 + 0.4), lambda u: 0.27 + 0.10 * math.sin(u * 6.8 + 1.5), lambda u: 0.46 + 0.12 * math.sin(u * 5.6 + 2.9), lambda u: 0.51 + 0.12 * math.sin(u * 5.6 + 2.9), lambda u: 0.78 + 0.08 * math.sin(u * 7.4 + 0.2), lambda u: 1.0]
    tone = [(NEONB, 0.70, 0.42), (COOL, 0.42, 0.22), (NEONB, 0.30, 0.16), (NEONA, 0.85, 0.85), (RIFT, 0.34, 0.16), (RIFT, 0.13, 0.05)]
    for i in range(nx):
        u0, u1 = i / nx, (i + 1) / nx
        for k, (s, ca, cb) in enumerate(tone):
            h = [z0 + (z1 - z0) * waves[j](u) for j, u in ((k, u0), (k, u1), (k + 1, u1), (k + 1, u0))]
            p.poly([(px(i), py(i), h[0]), (px(i + 1), py(i + 1), h[1]), (px(i + 1), py(i + 1), h[2]), (px(i), py(i), h[3])], s, [cb, cb, ca, ca])
    i = 12.6
    with p.at(px(i), py(i) - 0.20, z0 + (z1 - z0) * 0.63, rz=math.degrees(math.atan2(1.5 * math.pi / W * math.sin((i / nx - 0.5) * math.pi), 1))):
        p.poly([(x, 0, z) for x, z in circle(0, 0, 1.75, 14)], NEONC, [0.45 + 0.5 * max(0, math.sin(2 * math.pi * j / 14)) for j in range(14)])
        stroke(p, circle(0, 0, 2.35, 16), 0.24, NEONA, -0.02, closed=True, c=0.8)
        stroke(p, [(-3.6, -0.55), (-2.0, -0.35), (-0.4, -0.62), (1.4, -0.4), (3.2, -0.6)], 0.32, NEONB, -0.06, c=0.7)
    for x0, z, L in ((3.0, 0.86, 1.6), (4.4, 0.70, 1.1), (5.2, 0.9, 0.8), (1.6, 0.72, 0.7)):
        y = py(x0) - 0.12
        p.poly([(px(x0), y, z0 + 9.2 * z), (px(x0 + L), py(x0 + L) - 0.12, z0 + 9.2 * z), (px(x0 + L), py(x0 + L) - 0.12, z0 + 9.2 * z + 0.2), (px(x0), y, z0 + 9.2 * z + 0.2)], BULB, 0.5)
    for za, zb, s in ((z0 - 0.5, z0, IRON), (z1, z1 + 0.5, IRON)):
        for i in range(0, nx, 3):
            p.poly([(px(i), py(i) - 0.1, za), (px(i + 3), py(i + 3) - 0.1, za), (px(i + 3), py(i + 3) - 0.1, zb), (px(i), py(i) - 0.1, zb)], s)
            q = [(px(i), py(i) - 0.1, zb), (px(i + 3), py(i + 3) - 0.1, zb), (px(i + 3), -10.9, zb), (px(i), -10.9, zb)]
            p.poly(q, s)
            if za < 10:
                p.poly([(x, y, za) for x, y, _ in reversed(q)], s, 0.8)
    for sx in (-1, 1):
        x = sx * W / 2
        q = [(x, -12.7, z0 - 0.5), (x, -11, z0 - 0.5), (x, -11, z1 + 0.5), (x, -12.7, z1 + 0.5)]
        p.poly(q if sx > 0 else q[::-1], IRON)
    for x in (-8, 0, 8):
        p.glow(x, -17.5, 8.0, L_TEAL if x < 4 else L_PINK, 12, 0.7)
    # ครีบผนังด้านข้าง + หน้าต่างบันได
    for sx in (-1, 1):
        with p.at(sx * 20, 0, 0, rz=sx * 90):
            for i in range(6):
                x = -10 + i * 3.7
                p.box(x - 0.2, x + 0.2, -0.5, 0, 4.4, H - 0.4, WALL, skip="bd")
            p.box(-11, 12, -0.3, 0, 4.0, 4.4, TRIM, skip="blr") if sx > 0 else p.box(-12, 11, -0.3, 0, 4.0, 4.4, TRIM, skip="blr")
            p.rect(-2.4, 0.8, 5.0, H - 1.6, COOL, -0.05, [0.12, 0.12, 0.36, 0.36])
            shutter(p, 3.0, 7.0, 0.1, 3.4, 6, ZINC, -0.03, 0.1)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 13.1, sx * 19.6))
        for i in range(4):
            x = x0 + 0.8 + (x1 - x0 - 1.6) * i / 3
            p.box(x - 0.2, x + 0.2, -11.6, -11, 4.5, H - 0.4, WALL, skip="bd")
    p.box(-20.03, 20.03, -11.2, -10.8, H - 0.4, H + 0.5, TRIM, skip="")
    # หลังร้าน: ท่าขนของ
    with p.at(0, 12, 0, rz=180):
        for x in (-12, -6, 6):
            shutter(p, x - 1.8, x + 1.8, 0.8, 4.2, 5, ZINC, -0.03, 0.1)
        p.box(-14.5, -3.5, -1.6, 0, 0, 0.8, CONC, skip="bd")
        p.rect(9, 9.4, 1, H - 1, ZINC, -0.05)
    # หลังคา: ขอบ สกายไลต์ แผงแอร์
    for a, b, c, d in ((-20, 20, 11.6, 12), (-20, -19.6, -10.8, 11.6), (19.6, 20, -10.8, 11.6)):
        p.box(a, b, c, d, H - 0.01, H + 0.5, TRIM, skip="d")
    for i in range(4):
        y0 = -6 + i * 3.2
        p.poly([(-7, y0, H + 0.3), (7, y0, H + 0.3), (7, y0 + 1.6, H + 1.7), (-7, y0 + 1.6, H + 1.7)], WARM, [0.10, 0.10, 0.34, 0.34])
        p.poly([(7, y0 + 3.2, H + 0.3), (-7, y0 + 3.2, H + 0.3), (-7, y0 + 1.6, H + 1.7), (7, y0 + 1.6, H + 1.7)], CONC)
        for x, s in ((-7, -1), (7, 1)):
            q = [(x, y0, H + 0.3), (x, y0 + 3.2, H + 0.3), (x, y0 + 1.6, H + 1.7)]
            p.poly(q if s > 0 else q[::-1], TRIM)
    p.box(-7.3, 7.3, -6.3, 7.1, H - 0.01, H + 0.29, CONC, skip="d")
    p.poly([(13, -10.9, H), (-13, -10.9, H), (-13, -10.9, 17.1), (13, -10.9, 17.1)], IRON)
    for x, y in ((-15, -4), (-15, 2), (13, -5), (13, 0.5), (13, 6)):
        p.box(x - 1.5, x + 1.5, y - 1.7, y + 1.7, H, H + 1.6, ZINC, skip="d")
        p.poly([(x + a * 0.95, y + b * 0.95, H + 1.62) for a, b in circle(0, 0, 1.2, 8)], IRON)
    tank(p, -15.4, 7.8, H, 1.2, 2.3, 0.4)
    tank(p, -11.9, 8.6, H, 1.0, 2.0, 0.4)


# ================================================================ ริมคลอง (เสาลงใต้ z = 0 ถึง −1.5 เพื่อให้จมน้ำ)
SINK = 1.5


def posts(p, pts, z1, r=0.11, slot=WOODD, z0=-SINK, seg=4):
    for x, y in pts:
        p.tube([(x, y, z0), (x, y, z1)], r, slot, seg, c=[0.35, 0.95])


def deck(p, x0, x1, y0, y1, z, n, th=0.14, slots=(WOOD, WOODL), along="y", gap=0.02, edge=WOODD, skip=(), under=True):
    """พื้นไม้กระดาน n แผ่น  along = แกนยาวของแผ่น"""
    r = p.rng
    if along == "y":
        X = np.linspace(x0, x1, n + 1)
        for i in range(n):
            if i in skip:
                continue
            k = r.uniform(0.72, 1.0)
            p.flat(X[i] + gap, X[i + 1] - gap, y0 + r.uniform(0, 0.05), y1 - r.uniform(0, 0.05), z + r.uniform(-0.008, 0.008), slots[1] if r.random() < 0.3 else slots[0], k)
    else:
        Y = np.linspace(y0, y1, n + 1)
        for i in range(n):
            if i in skip:
                continue
            k = r.uniform(0.72, 1.0)
            p.flat(x0 + r.uniform(0, 0.05), x1 - r.uniform(0, 0.05), Y[i] + gap, Y[i + 1] - gap, z + r.uniform(-0.008, 0.008), slots[1] if r.random() < 0.3 else slots[0], k)
    p.box(x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, z - th, z - 0.02, edge, skip="" if under else "d", c=0.75)


def planks(p, x0, x1, z0, z1, n, slots=(WOOD, WALL), y=0.0, holes=(), tilt=0.0):
    """ผนังไม้ตีตั้งสลับโทน + ช่องเปิดแปะทับเอง"""
    X = np.linspace(x0, x1, n + 1)
    for i in range(n):
        p.rect(X[i], X[i + 1], z0, z1, slots[i % 2], y, p.rng.uniform(0.82, 1.0))


def gable_roof(p, hx, y0, y1, eave, ridge, over, n, slot=ACC, rib=0.07, under=WOODD, lip=0.14, ends=True):
    """หลังคาจั่ว สันตามแกน Y  hx = ครึ่งกว้างผนัง  over = ชายคายื่น"""
    k = (ridge - eave) / hx
    ze = eave - k * over
    for sg in (-1, 1):
        with p.at(0, 0, 0, rz=90 if sg > 0 else -90):
            # หลัง rz ±90: −Y ท้องถิ่นชี้ออกข้าง  x ท้องถิ่น = ±Y โลก
            a, b = (y0, y1) if sg > 0 else (-y1, -y0)
            tin(p, a, b, ridge, ze, hx + over, n, slot, rib=rib, lip=lip)
    if ends:
        for y, s in ((y0, -1), (y1, 1)):
            for sg in (-1, 1):
                q = [(0, y, ridge + 0.10), (sg * (hx + over), y, ze + 0.06), (sg * (hx + over), y, ze - 0.16), (0, y, ridge - 0.16)]
                p.poly(q, TRIM, 0.95, two=True)


def jar(p, x, y, z, r=0.42, h=0.85, slot=RUST, seg=7):
    """ตุ่มน้ำดิน"""
    p.lathe([(r * 0.62, 0), (r, h * 0.42), (r * 0.92, h * 0.74), (r * 0.62, h * 0.92), (r * 0.68, h)], slot, seg, (x, y, z), caps=(False, False), angle=70, c=[0.5, 0.85, 1.0, 0.8, 1.0])
    p.lathe([(r * 0.74, h), (r * 0.70, h + 0.05), (0, h + 0.10)], WOOD, seg, (x, y, z), caps=(False, False), angle=40)


def steps(p, x0, x1, y, z, n, run=0.32, rise=0.25, slot=WOOD):
    """บันไดไม้ลงน้ำทาง −Y"""
    for i in range(n):
        a = z - rise * (i + 1)
        p.box(x0, x1, y - run * (i + 1), y - run * i + 0.04, a - 0.06, a, slot, skip="b", c=0.95 - 0.1 * i)
    for x in (x0 - 0.05, x1 + 0.05):
        p.tube([(x, y + 0.05, z - 0.1), (x, y - run * n, z - rise * n - 0.12)], 0.06, WOODD, 4)


@piece("canal_house_a", row="timber", budget=900, amb=(0.64, 0.62, 0.72), aod=1.2, box=[4, 4], below=SINK, deck=1.0, light={"color": "#ffb45e", "z": 3.0, "y": -2.8, "range": 9})
def canal_house_a(p):
    """เรือนไม้จั่วสูงริมคลอง: จั่วหันหน้าน้ำ ชานหลังคาลาด ตุ่มน้ำ บันไดลงคลอง โคมสานหน้าประตู"""
    posts(p, [(x, y) for x in (-3.6, -1.2, 1.2, 3.6) for y in (-3.7, 3.6)] + [(x, 0) for x in (-3.6, 3.6)], 0.95, 0.13)
    deck(p, -4, 4, -4, 4, 1.0, 11, along="y")
    hx, y0, y1, e = 2.9, -1.2, 3.7, 3.75
    with p.at(0, y0, 0):
        planks(p, -hx, hx, 1.0, e, 10)
        p.poly([(-hx, 0, e), (hx, 0, e), (0, 0, 6.75)], WALL2)
        for i, w in enumerate((1.9, 1.15, 0.45)):                   # ช่องลมจั่วเรืองแสง
            p.rect(-w, w, e + 0.35 + i * 0.62, e + 0.72 + i * 0.62, WARM, -0.03, 0.42 - i * 0.06)
            p.rect(-0.05, 0.05, e + 0.35 + i * 0.62, e + 0.72 + i * 0.62, WOODD, -0.05)
        stroke(p, [(-hx, e), (hx, e)], 0.22, TRIM, -0.06)
        pane(p, -0.75, 0.75, 1.0, 3.2, WARM, -0.04, 0, 0, k=0.9, deco="")
        p.rect(-0.75, -0.42, 1.0, 3.2, WOODD, -0.06)
        p.rect(-0.36, 0.0, 1.02, 1.9, RUBBER, -0.055, 0.8)
        stroke(p, [(-0.8, 1.0), (-0.8, 3.25), (0.8, 3.25), (0.8, 1.0)], 0.12, TRIM, -0.07)
        for sx in (-1, 1):
            x = sx * 1.85
            pane(p, x - 0.42, x + 0.42, 1.9, 3.1, WARM, -0.04, 1, 1, 0.05, WOODD, k=0.8, deco="plant" if sx > 0 else "")
            stroke(p, [(x - 0.46, 1.86), (x + 0.46, 1.86), (x + 0.46, 3.14), (x - 0.46, 3.14)], 0.09, TRIM, -0.06, closed=True)
            with p.at(x + sx * 0.48, -0.05, 1.88, rz=-sx * 35):
                a, b = (-0.42, 0) if sx < 0 else (0, 0.42)
                p.box(a, b, -0.04, 0, 0, 1.25, ACC, skip="d")
            lit(p, x, 2.6)
        p.glow(0, -0.8, 2.6, L_WARM, 4.0, 1.0)
    for sx in (-1, 1):
        with p.at(sx * hx, 0, 0, rz=sx * 90):
            a, b = (y0, y1) if sx > 0 else (-y1, -y0)
            planks(p, a, b, 1.0, e, 5)
            pane(p, a + 1.9, a + 3.0, 1.9, 3.0, WARM if sx > 0 else GLASS, -0.04, 1, 0, 0.06, WOODD, k=0.7)
    with p.at(0, y1, 0, rz=180):
        p.rect(-hx, hx, 1.0, e, WALL)
        p.poly([(-hx, 0, e), (hx, 0, e), (0, 0, 6.75)], WALL2)
    gable_roof(p, hx, y0 - 0.55, y1 + 0.35, e, 6.75, 0.55, 8, ACC)
    p.box(-0.12, 0.12, y0 - 0.6, y1 + 0.4, 6.72, 6.92, TRIM, skip="d")
    # หลังคาชาน
    with p.at(0, y0 - 0.02, 0):
        tin(p, -3.7, 3.7, 3.72, 3.05, 2.55, 9, ZINC, lip=0.1)
    for x in (-3.5, 3.5):
        p.tube([(x, -3.6, 1.0), (x, -3.6, 3.1)], 0.08, WOOD, 4)
    lantern(p, -1.25, -3.0, 2.72, 0.26, slot=BULB, seg=6, fine=False, col=L_WARM, rng=3.6, pw=0.9)
    lantern(p, 1.55, -3.0, 2.78, 0.22, slot=LANT, seg=5, rng=3.0, pw=0.7)
    # ราวชาน บันได ตุ่ม กระถาง
    for a, b in (((-3.95, -3.9), (-1.0, -3.9)), ((1.0, -3.9), (3.95, -3.9))):
        p.tube([(*a, 1.75), (*b, 1.75)], 0.05, WOOD, 4)
        for i in range(4):
            x = a[0] + (b[0] - a[0]) * (i + 0.02) / 3
            p.tube([(x, a[1], 1.0), (x, a[1], 1.78)], 0.045, WOOD, 4)
    steps(p, -0.85, 0.85, -4.0, 1.0, 4)
    jar(p, -3.35, -1.75, 1.0)
    jar(p, -2.45, -1.65, 1.0, 0.36, 0.74)
    pot(p, 3.4, -1.75, 1.0, 0.22, 0.36)
    rosette(p, 3.4, -1.75, 1.36, 0.75, 6, 1.1)
    p.tube([(2.2, -3.7, 2.72), (3.5, -3.6, 2.72)], 0.02, IRON, 3)
    cloth(p, 2.55, 2.7, 0.5, 0.7, ACC2, -3.68)
    cloth(p, 3.1, 2.7, 0.42, 0.55, BLUE, -3.63)


@piece("canal_house_b", row="rose", budget=900, amb=(0.64, 0.62, 0.72), aod=1.2, box=[4, 4], below=SINK, deck=1.0, light={"color": "#ffd08a", "z": 3.0, "y": -3.2, "range": 10})
def canal_house_b(p):
    """ร้านชำริมคลองหลังคาสังกะสี: เปิดโล่งทั้งหน้า ของแขวนเต็มคาน ห้องใต้หลังคายกสูง ถังน้ำมันลอยแพ เสาอากาศ"""
    posts(p, [(x, y) for x in (-3.6, 0, 3.6) for y in (-3.7, 0, 3.6)], 0.95, 0.13)
    deck(p, -4, 4, -4, 4, 1.0, 9, along="x", slots=(WOOD, WALL))
    y0, y1, hx = -1.6, 3.7, 3.6
    with p.at(0, y0, 0):
        p.wall(-hx, hx, 1.0, 3.9, WALL, [(-2.7, 1.5, 1.05, 3.2)])
        room(p, -2.7, 1.5, 1.05, 3.2, 2.0, goods=18, shelves=3, k=1.0)
        p.box(-2.5, 0.3, -0.35, 0.25, 1.0, 1.85, WOOD, skip="bd", t=WOODL)
        wares(p, -2.45, 0.2, 1.85, 0.42, 7, 0.0, 0.9)
        pane(p, 2.0, 3.1, 1.9, 3.0, WARM, -0.03, 1, 1, 0.06, WOODD, k=0.7, deco="cat")
        ledge(p, 1.9, 3.2, 1.78, 0.12, 0.2, TRIM, "lr")
        lit(p, 2.5, 2.5)
        tin(p, -3.95, 3.95, 3.75, 3.1, 2.3, 9, ZINC, lip=0.12)
        for i, x in enumerate((-2.9, -2.1, -1.2, 0.5, 1.3)):        # ของแขวนใต้ชายคา
            s = (RED, ACC2, BLUE, LEAF, CREAM)[i]
            p.lathe([(0.02, -0.55), (0.17, -0.34), (0.12, -0.1), (0.02, 0)], s, 4, (x, -1.55, 3.05), caps=(False, False), angle=10)
    for sx in (-1, 1):
        with p.at(sx * hx, 0, 0, rz=sx * 90):
            a, b = (y0, y1) if sx > 0 else (-y1, -y0)
            p.grid(a, b, 1.0, 3.9, 3, 1, WALL)
            for i in range(6):
                x = a + (b - a) * (i + 0.5) / 6
                p.rect(x - 0.05, x + 0.05, 1.0, 3.9, WOODD, -0.02)
            pane(p, a + 1.0, a + 2.0, 2.0, 3.0, GLASS if sx < 0 else WARM, -0.05, 1, 0, 0.06, WOODD, k=0.6)
    with p.at(0, y1, 0, rz=180):
        p.rect(-hx, hx, 1.0, 3.9, WALL2)
        pane(p, -0.5, 0.5, 1.0, 3.0, WOODD, -0.03, 0, 1, c=0.8)
    for x in (-3.6, 3.6):
        p.tube([(x, -3.7, 1.0), (x, -3.7, 3.2)], 0.08, WOOD, 4)
    # หลังคาใหญ่ สันตามแกน X + ห้องใต้หลังคา
    with p.at(0, 1.05, 0):
        tin(p, -3.95, 3.95, 5.35, 3.82, 3.1, 9, RUST, lip=0.1)
        with p.at(rz=180):
            tin(p, -3.95, 3.95, 5.35, 3.75, 3.2, 9, RUST, lip=0.1, two=False)
        for sx in (-1, 1):
            q = [(sx * hx, -2.65, 3.9), (sx * hx, 2.65, 3.9), (sx * hx, 0, 5.3)]
            p.poly(q if sx > 0 else q[::-1], WALL2)
    with p.at(-1.2, 0.2, 0):
        shed(p, -1.3, 1.3, -1.6, 1.8, 4.3, 6.135, 6.88, WALL)
        with p.at(0, -1.6, 0):
            pane(p, -0.8, 0.8, 4.95, 5.8, WARM, -0.03, 2, 0, 0.06, WOODD, curtain=0.33)
            lit(p, 0, 5.4)
        tin(p, -1.65, 1.65, 6.95, 6.05, 4.1, 5, ZINC, y=2.1, lip=0.1)
    p.tube([(2.6, 2.0, 4.6), (2.6, 2.0, 7.0)], 0.035, IRON, 3)
    for z, w in ((6.8, 0.5), (6.45, 0.7)):
        p.tube([(2.6 - w, 2.0, z), (2.6 + w * 0.6, 2.0, z)], 0.022, IRON, 3)
    # ของหน้าชาน
    for x, y, s in ((-3.4, -2.6, BLUE), (-2.75, -2.75, RUST)):
        p.lathe([(0.29, 0), (0.29, 0.85)], s, 7, (x, y, 1.0), angle=60, c=[0.6, 1.0])
    p.box(2.2, 3.0, -3.0, -2.4, 1.0, 1.35, RED, skip="d")
    p.box(2.3, 2.95, -2.95, -2.45, 1.35, 1.68, BLUE, skip="d")
    lantern(p, -0.4, -3.75, 2.75, 0.25, seg=6, rng=3.2, pw=0.8)
    lantern(p, 2.6, -3.75, 2.75, 0.25, seg=6, rng=3.2, pw=0.8)
    for a, b in (((-3.95, -3.92), (-1.3, -3.92)), ((1.6, -3.92), (3.95, -3.92))):
        p.tube([(*a, 1.7), (*b, 1.7)], 0.045, WOOD, 4)
        for i in range(3):
            x = a[0] + (b[0] - a[0]) * (0.02 + i * 0.48)
            p.tube([(x, a[1], 1.0), (x, a[1], 1.72)], 0.04, WOOD, 4)
    steps(p, -0.9, 1.2, -4.0, 1.0, 3)


@piece("canal_house_c", row="slate", budget=900, amb=(0.62, 0.60, 0.72), aod=1.2, box=[4, 4], below=SINK, deck=1.0, light={"color": "#a65cff", "z": 2.6, "y": -2.0, "range": 8})
def canal_house_c(p):
    """เรือนร้างเอียง: เสาทรุดข้างหนึ่ง หลังคาโหว่เห็นจันทัน ไม้เลื้อยคลุม ผลึกแทงขึ้นจากน้ำทะลุชาน เหลือตะเกียงดวงเดียว"""
    posts(p, [(-3.6, -3.7), (-1.2, -3.7), (3.6, -3.7), (-3.6, 0), (3.6, 0), (-3.6, 3.6), (0, 3.6), (3.6, 3.6)], 0.95, 0.13)
    deck(p, -4, 4, -4, 4, 1.0, 11, along="y", skip=(6, 7), slots=(WOOD, WOODD))
    with p.at(0.1, 0.4, 0.98, ry=-5.5, rx=2.5):
        hx, y0, y1, e = 2.7, -1.6, 3.0, 2.7
        with p.at(0, y0, 0):
            planks(p, -hx, hx, 0, e, 9, (WOOD, WOODD))
            p.poly([(-hx, 0, e), (hx, 0, e), (0, 0, 5.2)], WOODD)
            p.rect(-0.6, 0.6, 0, 2.1, RUBBER, -0.03, 0.7)
            with p.at(0.62, -0.05, 0, rz=48, ry=6):
                p.box(0, 0.95, -0.06, 0, 0.0, 2.0, ACC, skip="d")
            for x, on in ((-1.75, 0), (1.75, 0)):
                p.rect(x - 0.45, x + 0.45, 0.85, 2.0, RUBBER, -0.03, 0.7)
                with p.at(x, -0.07, 1.4, ry=14 if x < 0 else -20):
                    p.box(-0.62, 0.62, -0.05, 0, -0.1, 0.1, WOODL, skip="b")
                with p.at(x, -0.09, 1.55, ry=-24 if x < 0 else 9):
                    p.box(-0.62, 0.62, -0.05, 0, -0.09, 0.09, WOOD, skip="b")
        for sx in (-1, 1):
            with p.at(sx * hx, 0, 0, rz=sx * 90):
                a, b = (y0, y1) if sx > 0 else (-y1, -y0)
                planks(p, a, b, 0, e, 5, (WOOD, WOODD))
        gb = [(-hx, 0, 0), (hx, 0, 0), (hx, 0, e), (0, 0, 5.2), (-hx, 0, e)]
        with p.at(0, y1, 0, rz=180):
            p.poly(gb, WOODD)
        with p.at(0, y1 - 0.06, 0):                                 # ผิวในที่มองผ่านรูหลังคา
            p.poly(gb, WOOD, 0.8)
        with p.at(0, y0 + 0.06, 0, rz=180):
            p.poly(gb, WOOD, 0.7)
        for sx in (-1, 1):
            with p.at(sx * (hx - 0.05), 0, 0, rz=-sx * 90):
                p.rect(-y1 if sx > 0 else y0, -y0 if sx > 0 else y1, 0, e, WOOD, 0, 0.7)
        # หลังคา: ซ้ายเต็ม ขวาโหว่
        k = (5.2 - e) / hx
        ov = 0.55
        with p.at(rz=-90):
            tin(p, -y1 - 0.3, -y0 + 0.5, 5.2, e - k * ov, hx + ov, 7, ZINC, lip=0.12)
        with p.at(rz=90):
            tin(p, y0 - 0.5, y0 + 1.1, 5.2, e - k * ov, hx + ov, 2, ZINC, lip=0.12)
            tin(p, y1 - 1.0, y1 + 0.3, 5.2, e - k * ov, hx + ov, 2, RUST, lip=0.12)
            tin(p, y0 + 1.1, y1 - 1.0, 5.2, 4.35, 0.95, 3, ZINC, lip=0)
            for i in range(3):
                x = y0 + 1.5 + i * 0.75
                p.tube([(x, -0.8, 4.4), (x, -hx - ov, e - k * ov)], 0.055, WOODD, 4)
            p.tube([(y0 + 1.0, -1.9, 3.42), (y1 - 0.9, -1.9, 3.42)], 0.05, WOODD, 4)
            with p.at(1.3, -3.6, 0.6, rx=-68, ry=12):              # แผ่นสังกะสีร่วงพิงผนัง
                tin(p, -0.6, 0.6, 1.5, 0.0, 0.05, 2, RUST, lip=0)
        for y in (y0 - 0.5, y1 + 0.3):
            for sg in (-1, 1):
                p.poly([(0, y, 5.28), (sg * (hx + ov), y, e - k * ov + 0.06), (sg * (hx + ov), y, e - k * ov - 0.14), (0, y, 5.04)], WOODD, two=True)
        # ไม้เลื้อย
        with p.at(0, y0 - 0.08, 0):
            for x, z, L, n in ((-2.5, 2.9, 2.2, 7), (-1.9, 3.5, 1.5, 5), (2.4, 2.8, 1.6, 5), (0.9, 4.2, 1.3, 4)):
                vine(p, x, 0, z, L, n, 0.42)
        with p.at(-hx - 0.05, 0, 0, rz=-90):
            for x, L in ((-1.6, 2.4), (0.2, 1.7), (1.2, 2.2)):
                vine(p, x, 0, 2.7, L, 6, 0.45)
    # ผลึกทะลุชาน
    for b, d, L, rr, e in (((0.75, -2.6, -0.6), (0.10, -0.10, 1.0), 4.3, 0.36, 0.045), ((1.15, -2.9, -0.4), (0.45, -0.30, 1.0), 3.0, 0.26, 0.035), ((0.45, -3.0, -0.3), (-0.35, -0.35, 1.0), 2.4, 0.22, 0.03), ((0.9, -2.0, -0.2), (0.15, 0.35, 1.0), 2.6, 0.22, 0)):
        crystal(p, b, d, L, rr, edge=e)
    p.glow(0.8, -3.1, 2.4, L_RIFT, 4.6, 1.4)
    p.glow(0.8, -2.4, 0.2, L_RIFT, 3.0, 0.8)
    # ตะเกียงบนเสา
    p.tube([(-3.7, -3.75, 1.0), (-3.7, -3.75, 2.9), (-3.25, -3.75, 3.0)], 0.05, WOODD, 4)
    lantern(p, -3.28, -3.75, 2.65, 0.2, slot=BULB, seg=5, col=L_WARM, rng=3.4, pw=1.0)
    jar(p, -3.3, -2.2, 1.0, 0.4, 0.8)
    with p.at(-2.2, -3.1, 1.22, ry=96, rz=30):
        jar(p, 0, 0, -0.3, 0.30, 0.62)


@piece("walkway", row="timber", budget=500, amb=(0.70, 0.68, 0.78), aod=0.8, box=[2, 1], below=SINK, deck=1.0)
def walkway(p):
    """ทางไม้ริมคลอง 4×2 ม. (x −2..2) ต่อกันได้ พื้นที่ z=1 เท่าพื้นเรือน"""
    posts(p, [(-1.9, -0.85), (-1.9, 0.85), (0.1, -0.85), (0.1, 0.85)], 0.98, 0.10)
    for y in (-0.85, 0.85):
        p.box(-2, 2, y - 0.07, y + 0.07, 0.78, 0.93, WOODD)
    n = 12
    for i in range(n):
        if i == 7:
            continue
        x0 = -2 + 4 * i / n
        r = p.rng
        s = WOODL if i in (3, 9) else WOOD
        with p.at(x0 + 2 / n, 0, 0.965, rz=0 if i in (0, n - 1) else r.uniform(-1.8, 1.8), rx=r.uniform(-0.5, 0.5)):
            p.box(-2 / n + 0.018, 2 / n - 0.018, -1 + r.uniform(0, 0.06), 1 - r.uniform(0, 0.06), -0.035, 0.035, s, skip="d", c=r.uniform(0.78, 1.0))
    # ราวเชือกด้านหลัง
    for x in (-1.9, 0.1):
        p.tube([(x, 0.93, 0.8), (x, 0.93, 1.95)], 0.055, WOOD, 4, caps=(False, True))
    cable(p, (-1.9, 0.93, 1.85), (0.1, 0.93, 1.85), 0.16, 4, 0.03, ACC2)
    cable(p, (0.1, 0.93, 1.85), (2.0, 0.93, 1.80), 0.16, 4, 0.03, ACC2)
    bulb(p, -1.9, 0.93, 2.06, 0.075, rng=2.8, pw=0.8)


@piece("pier", row="timber", budget=500, amb=(0.68, 0.66, 0.77), aod=0.9, box=[3, 4], below=SINK, deck=0.35, light={"color": "#ffc46a", "z": 2.7, "x": 2.6, "y": -3.4, "range": 8})
def pier(p):
    """ท่าเรือไม้ 6×8 ม. ฝั่งน้ำ = −Y พื้นที่ z=0.35  เสาผูกเรือ ยางกันกระแทก โคมเสา ลังของ"""
    posts(p, [(x, y) for x in (-2.8, 0, 2.8) for y in (-3.8, -0.6)] + [(-2.8, 3.0), (2.8, 3.0)], 0.3, 0.13)
    deck(p, -3, 3, -4, 4, 0.35, 14, along="x", th=0.2, skip=(9,), under=False)
    for x in (-2.8, 0.0):                                            # เสาผูกเรือ + เชือก
        p.tube([(x, -3.8, 0.3), (x, -3.8, 1.15)], 0.12, WOODD, 5, caps=(False, True))
        p.tube([(x + 0.14 * math.cos(a), -3.8 + 0.14 * math.sin(a), 0.75) for a in (0, 1.05, 2.1, 3.14, 4.19, 5.24)], 0.035, ACC2, 3, closed=True)
    cable(p, (-2.8, -3.8, 0.8), (0, -3.8, 0.8), 0.28, 5, 0.03, ACC2)
    for x in (-1.6, 1.4):                                            # ยางรถเก่า
        p.lathe([(0.17, -0.07), (0.34, -0.08), (0.36, 0.0), (0.34, 0.08), (0.17, 0.07)], RUBBER, 8, (x, -4.08, -0.05), axis=(0, -1, 0), caps=(False, False), angle=60)
    p.tube([(2.8, -3.8, 0.3), (2.8, -3.8, 2.75), (2.35, -3.8, 2.95)], 0.07, WOOD, 4)
    lantern(p, 2.38, -3.8, 2.6, 0.24, slot=BULB, seg=6, fine=False, col=L_WARM, rng=5.0, pw=1.2)
    with p.at(-2.1, 2.4, 0.36, rz=14):
        p.box(-0.45, 0.45, -0.4, 0.4, 0, 0.7, WOOD, skip="d")
        stroke(p, [(-0.45, 0.02), (0.45, 0.68)], 0.10, WOODL, -0.42)
        stroke(p, [(-0.40, 0.05), (0.40, 0.05), (0.40, 0.65), (-0.40, 0.65)], 0.09, WOODL, -0.415, closed=True)
    with p.at(-1.05, 2.75, 0.36, rz=-20):
        p.box(-0.32, 0.32, -0.3, 0.3, 0, 0.5, WOODL, skip="d")
    p.lathe([(0.30, 0), (0.30, 0.10), (0.16, 0.14), (0.16, 0.05)], ACC2, 8, (0.9, 2.6, 0.36), caps=(False, False), angle=30)
    p.box(-1.4, 1.4, 4.0, 4.7, 0.0, 0.18, WOOD, skip="fd", c=0.95)


@piece("boat_stop", row="teal", budget=900, amb=(0.66, 0.65, 0.76), aod=1.0, box=[3, 4], below=SINK, deck=0.35, light={"color": "#6fe6d6", "z": 2.9, "y": -1.0, "range": 11})
def boat_stop(p):
    """ท่าเรือด่วน 6×8 ม. ฝั่งน้ำ = −Y: หลังคาจั่วเตี้ยพร้อมไฟเส้น ม้านั่ง ป้ายนีออนรูปเรือ โป๊ะลงเรือ"""
    posts(p, [(x, y) for x in (-2.8, 2.8) for y in (-3.8, 0.0, 3.0)] + [(0, -3.8)], 0.3, 0.14)
    deck(p, -3, 3, -4, 4, 0.35, 13, along="x", th=0.22, under=False)
    for x in (-2.55, 2.55):
        for y in (-2.0, 2.4):
            p.box(x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0.35, 3.1, TRIM, skip="td")
            p.box(x - 0.16, x + 0.16, y - 0.16, y + 0.16, 0.35, 0.75, CONC, skip="d")
    # หลังคา สันตามแกน X
    with p.at(0, 0.2, 0):
        tin(p, -3.15, 3.15, 4.05, 3.05, 2.9, 8, ACC, lip=0.16)
        with p.at(rz=180):
            tin(p, -3.15, 3.15, 4.05, 3.05, 2.9, 8, ACC, lip=0.16)
        for sx in (-1, 1):
            q = [(sx * 2.62, -2.3, 3.2), (sx * 2.62, 2.3, 3.2), (sx * 2.62, 0, 4.0)]
            p.poly(q, WALL, two=True)
        p.box(-3.15, 3.15, -0.12, 0.12, 4.02, 4.18, TRIM, skip="d")
        for x in (-1.6, 1.6):
            p.box(x - 0.75, x + 0.75, -0.08, 0.08, 3.02, 3.12, IRON, skip="d")
            p.flat(x - 0.7, x + 0.7, -0.07, 0.07, 3.01, BULB, up=False)
            p.glow(x, 0, 2.8, L_BULB, 4.6, 1.0)
    p.rect(-3.1, 3.1, 3.02, 3.09, NEONB, -2.76, 0.9, two=True)
    p.glow(0, -3.4, 2.9, L_TEAL, 5.0, 0.7)
    # ผนังหลัง + ม้านั่ง
    with p.at(0, 2.45, 0):
        p.box(-2.45, 2.45, 0, 0.08, 0.9, 2.4, WALL, skip="d", c=0.95)
        stroke(p, [(-2.3, 1.05), (-0.5, 1.05), (-0.5, 2.25), (-2.3, 2.25)], 0.06, TRIM, -0.02, closed=True)
        # แผนผังเส้นทางนามธรรม
        p.rect(-2.27, -0.53, 1.08, 2.22, COOL, -0.012, 0.35)
        stroke(p, [(-2.1, 1.25), (-1.7, 1.7), (-1.3, 1.55), (-0.95, 2.0), (-0.65, 2.05)], 0.07, NEONC, -0.03)
        stroke(p, [(-2.1, 2.05), (-1.75, 1.9), (-1.3, 1.55), (-1.05, 1.25)], 0.05, NEONA, -0.026)
        p.box(0.1, 2.2, -0.55, 0.0, 0.75, 0.84, WOODL)
        for x in (0.3, 2.0):
            p.box(x - 0.06, x + 0.06, -0.45, -0.05, 0.35, 0.75, IRON, skip="td")
    # ป้ายนีออนรูปเรือ
    with p.at(0, -2.3, 4.0):
        for x in (-1.0, 1.0):
            p.tube([(x, 0.6, -0.55), (x, 0.1, 0.2)], 0.045, IRON, 3)
        p.box(-1.55, 1.55, -0.12, 0.12, 0.1, 1.35, IRON)
        for sd in (0, 180):
            with p.at(rz=sd):
                stroke(p, [(-1.15, 0.78), (-0.85, 0.42), (0.75, 0.42), (1.2, 0.95), (0.7, 0.72), (-1.15, 0.78)], 0.08, NEONB, -0.14)
                stroke(p, [(-0.6, 0.78), (-0.5, 1.08), (0.35, 1.08), (0.45, 0.74)], 0.07, NEONC, -0.14)
                stroke(p, [(-1.3, 0.28), (-0.9, 0.2), (-0.45, 0.28), (0.0, 0.2), (0.45, 0.28), (0.9, 0.2), (1.3, 0.28)], 0.06, NEONA, -0.14)
        p.glow(0, -0.9, 0.7, L_TEAL, 3.4, 0.7)
    # โป๊ะยื่นน้ำ ห่วงชูชีพ
    p.box(-1.1, 1.1, -5.2, -4.0, 0.0, 0.16, WOOD, skip="bd", t=WOODL)
    with p.at(2.55, -2.13, 1.75):
        p.tube([(0.30 * math.cos(a * 0.785), -0.02, 0.30 * math.sin(a * 0.785)) for a in range(8)], 0.075, RED, 4, closed=True)
