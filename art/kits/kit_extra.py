"""ตัวช่วยเสริมของชุดดันเจียน kit_A (หิมพานต์กลับหัว) และ kit_S (บาดาลไร้แสง) ต่อยอดจาก kit_common

* ของมีชีวิต: รากเกาะผนัง กิ่งก้านบิดเกลียว ใบไม้พับ ดอกไม้ ผลเรืองแสง เถาวัลย์ พุ่มใบ       (kit_A)
* ลายปูนปั้น: กนกเปลวเขียนเอง กรอบซุ้ม กระเบื้องเบญจรงค์แตก บัวตูม                          (kit_A)
* ของใต้น้ำ: ไฟเปลว โซ่ กระดูกสันหลัง ซี่โครง เขี้ยว กะโหลกจระเข้ ท้องเรือ สาหร่าย ลูกแก้วทุ่น ลายคลื่น  (kit_S)

ทุกฟังก์ชันรับ p = Piece เป็นตัวแรก และวาดในพิกัดท้องถิ่นของ p.at(...)
"""
import math

from kit_common import S, TAU, fill, np, stroke, unit

V = np.array
DOWN = V([0, 0, -1.0])


def lerp(a, b, t):
    return a + (b - a) * t


def cat(pts, n):
    """เส้นโค้งผ่านทุกจุด n+1 จุด"""
    return np.asarray(S.catmull(np.asarray(pts, float), n + 1), float)


def tangents(P):
    d = [unit(P[i + 1] - P[i]) for i in range(len(P) - 1)]
    return [d[0]] + [unit(a + b) for a, b in zip(d, d[1:])] + [d[-1]]


def ramp(r, n):
    """ค่าต่อจุด n จุด จากเลขเดียวหรือรายการ"""
    return np.full(n, float(r)) if not hasattr(r, "__len__") else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r)


# ================================================================ รากและกิ่ง
def hroot(p, pts, r, slots, n=5, m=4, a=100.0, c=1.0, wob=0.07, ang=26.0, ymin=-0.345, exact=False, tip=None):
    """รากใหญ่เกาะผนัง เห็นเฉพาะครึ่งหน้า (2*m*n tris)  pts = (x, y, z) เส้นกลาง  r = รัศมี (รายการได้)  slots = ช่องสีต่อแถบ ซ้ายไปขวา
    ymin = ยื่นเข้าห้องได้ไม่เกินนี้  c = แสงต่อจุดตามยาว"""
    q = p.rng
    P = np.asarray(pts, float) if exact else cat(pts, n)
    k = len(P)
    T, R = tangents(P), ramp(r, k)
    A = [math.radians(-a + 2 * a * j / m) for j in range(m + 1)]
    secs = []
    for i in range(k):
        f = V([0, -1.0, 0])
        f = unit(f - T[i] * (f @ T[i]))
        s = np.cross(T[i], f)
        sec = []
        for t in A:
            w = P[i] + (f * math.cos(t) + s * math.sin(t)) * R[i] * (1 + q.uniform(-wob, wob))
            sec.append((w[0], max(w[1], ymin), w[2]))
        secs.append(sec)
    if tip is not None:
        spike(p, secs[-1], tip, slots, False, (float(ramp(c, k)[-1]),) * 2, ang)
    return p.loft(secs, slots, closed=False, angle=ang, c=list(ramp(c, k)))


def limb(p, pts, r, slots, seg=6, n=None, twist=0.0, lob=None, caps=(None, None), ang=30.0, c=None, wob=0.0, ph=0.0, sq=1.0, zmin=None, tip=None):
    """กิ่ง/ลำต้นเต็มรอบ (2*seg*n tris)  twist = บิดรวม (องศา)  lob = ตัวคูณรัศมีวนรอบหน้าตัด (ทำสันเกลียว)  sq = บีบแกนข้าง"""
    q = p.rng
    P = cat(pts, n) if n else np.asarray(pts, float)
    k = len(P)
    T, R = tangents(P), ramp(r, k)
    ref = V([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else V([0, 1.0, 0])
    x = unit(np.cross(ref, T[0]))
    secs = []
    for i in range(k):
        if i:
            v, cs = np.cross(T[i - 1], T[i]), float(T[i - 1] @ T[i])
            if cs > -0.999:
                x = x * cs + np.cross(v, x) + v * (v @ x) / (1 + cs)
        x = unit(x - T[i] * (x @ T[i]))
        y = np.cross(T[i], x)
        sec = []
        for j in range(seg):
            t = TAU * j / seg + math.radians(ph + twist * i / (k - 1))
            rr = R[i] * (lob[j % len(lob)] if lob else 1.0) * (1 + q.uniform(-wob, wob))
            w = P[i] + (x * math.cos(t) + y * math.sin(t) * sq) * rr
            sec.append((w[0], w[1], w[2] if zmin is None else max(w[2], zmin)))
        secs.append(sec)
    if tip is not None:
        t = P[-1] + T[-1] * tip if not hasattr(tip, "__len__") else tip
        spike(p, secs[-1], t, slots, True, (1.0, 1.0) if c is None else (float(ramp(c, k)[-1]),) * 2, ang)
    return p.loft(secs, slots, closed=True, caps=caps, angle=ang, c=None if c is None else list(ramp(c, k)))


def spike(p, sec, tip, slots, closed=False, c=(1.0, 1.0), ang=40.0):
    """ปิดปลายหน้าตัดสุดท้ายเป็นยอดแหลม (m tris)  sec = จุดของหน้าตัด (เรียงเหมือน loft)"""
    m = len(sec)
    fc, fs = [], []
    for k in range(m if closed else m - 1):
        sl = slots[k % len(slots)] if hasattr(slots, "__len__") else slots
        if sl is not None:
            fc.append((k, (k + 1) % m, m))
            fs.append(sl)
    p.mesh([tuple(q) for q in sec] + [tuple(tip)], fc, fs[0], ang, [c[0]] * m + [c[1]], fs)


def groove(p, pts, w, slot, y=None, c=1.0):
    """ร่องเปลือกไม้: เส้นเรียวแหลมสองปลาย บนจุด 3 มิติ (x, y, z) หันออก −Y"""
    P = np.asarray(pts, float)
    n = len(P)
    T = tangents(P)
    L, R = [], []
    for i in range(n):
        s = unit(np.cross(T[i], V([0, -1.0, 0])))
        k = w * 0.5 * math.sin(math.pi * min(1.0, max(0.0, i / (n - 1))))
        L.append(P[i] - s * k)
        R.append(P[i] + s * k)
    for i in range(n - 1):
        q = [L[i], R[i], R[i + 1], L[i + 1]]
        if i == 0:
            q = [P[0], R[1], L[1]]
        elif i == n - 2:
            q = [L[i], R[i], P[-1]]
        p.poly([tuple(t) for t in q], slot, c)


# ================================================================ ใบ ดอก ผล
def leaf(p, b, d, L, w, slot, up=(0, 0, 1), fold=0.25, c=1.0, two=True, slot2=None, mid=0.42, droop=0.0, cc=0.85):
    """ใบไม้พับกลาง โคนที่ b ชี้ทาง d หงายไปทาง up  (2 tris, สองด้าน 4)"""
    b, d = np.asarray(b, float), unit(d)
    s = np.cross(d, np.asarray(up, float))
    s = unit(s) if np.linalg.norm(s) > 1e-6 else unit(np.cross(d, V([1.0, 0, 0])))
    n = np.cross(s, d)
    t = b + d * L - n * droop * L
    m = b + d * L * mid
    l_, r_ = m + s * w * 0.5 + n * fold * w, m - s * w * 0.5 + n * fold * w
    p.poly([tuple(b), tuple(l_), tuple(t)], slot, c, two)
    p.poly([tuple(b), tuple(t), tuple(r_)], slot if slot2 is None else slot2, c * cc, two)


def fallen(p, x, y, a, L, w, slot, z=0.008, c=1.0, slot2=None):
    """ใบไม้แบนบนพื้น พับกลางเล็กน้อย (2 tris)"""
    u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
    P = lambda s, t, h: (x + u * s - v * t, y + v * s + u * t, z + h)          # noqa: E731
    p.poly([P(-L / 2, 0, 0), P(-L * 0.05, -w / 2, 0.004), P(L / 2, 0, 0)], slot, c)
    p.poly([P(-L / 2, 0, 0), P(L / 2, 0, 0), P(-L * 0.05, w / 2, 0.004)], slot if slot2 is None else slot2, c * 0.78)


def bloom(p, x, y, z, r, slot, n=5, d=(0, -1, 0), cup=0.30, ph=None, c=1.0, two=False, eye=None, wide=0.80, c0=0.45, ec=1.0):
    """ดอกไม้กลีบเดี่ยว บานไปทาง d (2n tris + ตา 3)"""
    R = S.basis_from_dir(unit(d)).astype(float)
    ph = p.rng.uniform(0, TAU) if ph is None else math.radians(ph)
    o = V([x, y, z])
    P = lambda q, a, h: tuple(o + R @ V([q * math.cos(a), q * math.sin(a), h]))          # noqa: E731
    for i in range(n):
        a, w = ph + TAU * i / n, math.pi / n * wide
        p.poly([P(r * 0.10, a, 0), P(r * 0.60, a - w, r * cup * 0.55), P(r, a, r * cup), P(r * 0.60, a + w, r * cup * 0.55)], slot, [c * c0, c * 0.85, c, c * 0.85], two)
    if eye is not None:
        p.poly([P(r * 0.17, ph + TAU * (i + 0.5) / 5, r * cup * 0.22 + 0.006) for i in range(5)], eye, ec)


def bud(p, x, y, z, r, h, slot, seg=6, c=1.0, slots=None, tip=None, tc=1.0):
    """บัวตูมหัวเสา ฐานที่ z (5*seg tris)"""
    pr = [(r * 0.55, 0), (r, h * 0.34), (r * 0.60, h * 0.70), (0.0, h)]
    p.lathe(pr, slot, seg, (x, y, z), caps=(False, False), angle=32, c=[0.7 * c, 1.0 * c, 1.0 * c, 1.1 * c], fslots=slots)
    if tip is not None:
        p.lathe([(0, -r * 0.16), (r * 0.16, 0), (0, r * 0.30)], tip, 4, (x, y, z + h), caps=(False, False), angle=10, c=tc)


def fruit(p, x, y, z, r, slot, cap=None, seg=5, c=1.0, rz=1.25, stem=0.0, sslot=None):
    """ผลเรืองแสงห้อย กลางผลที่ (x, y, z) ปลายผลชี้ลง (4*seg tris + ฝา + ก้าน)"""
    p.lathe([(0, -r * rz), (r, -r * 0.10), (r * 0.62, r * 0.72)], slot, seg, (x, y, z), caps=(False, cap is None), angle=70, c=[c, 0.9 * c, 0.6 * c])
    if cap is not None:
        p.lathe([(r * 0.86, r * 0.52), (r * 0.10, r * 1.25)], cap, seg, (x, y, z), caps=(False, False), angle=20, c=1.0)
    if stem and sslot is not None:
        p.tube([(x, y, z + r * 1.1), (x, y, z + r * 1.1 + stem)], max(0.008, r * 0.09), sslot, 3)


def hangleaf(p, x, y, z, L, w, slot, az=None, tilt=18.0, c=1.0, two=True, slot2=None):
    """ใบห้อยลงตามก้าน (2-4 tris)"""
    az = p.rng.uniform(0, 360) if az is None else az
    t = math.radians(tilt)
    a = math.radians(az)
    leaf(p, (x, y, z), (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), -math.cos(t)), L, w, slot, up=(math.cos(a), math.sin(a), 0.01), c=c, two=two, slot2=slot2)


def vine(p, pts, w, slot, leaves=5, L=0.17, lw=0.09, lslot=None, c=1.0, lslot2=None, two=False, side=1.0):
    """เถาห้อยหน้าผนัง: เส้นแบนหันออก −Y + ใบสลับข้าง (2*(n-1) + 2*leaves tris)  pts = (x, y, z) จากบนลงล่าง"""
    q = p.rng
    P = np.asarray(pts, float)
    for a, b in zip(P, P[1:]):
        s = unit(np.cross(b - a, V([0, -1.0, 0]))) * w / 2
        p.poly([tuple(a - s), tuple(a + s), tuple(b + s), tuple(b - s)][::-1] if (np.cross((a + s) - (a - s), b - a))[1] > 0 else [tuple(a - s), tuple(a + s), tuple(b + s), tuple(b - s)], slot, c)
    D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for i in range(leaves):
        t = (i + q.uniform(0.35, 0.75)) / leaves * D[-1]
        o = V([np.interp(t, D, P[:, k]) for k in range(3)]) + V([0, -0.012, 0])
        sg = side if i % 2 else -side
        d = V([sg * q.uniform(0.5, 0.95), -q.uniform(0.10, 0.35), -q.uniform(0.45, 0.95)])
        leaf(p, o, d, L * q.uniform(0.8, 1.2), lw, slot if lslot is None else lslot, up=(0, -1, 0.25), fold=0.15, c=c * q.uniform(0.8, 1.1), two=two, slot2=lslot2)


def clump(p, x, y, z, r, h, slot, seg=7, c=(0.55, 0.85, 1.0), sq=1.0, rows=3, jag=0.14, ang=22.0, slots=None, down=True, ph=None):
    """พุ่มใบเหลี่ยม  down = ป่องด้านล่าง (ต้นไม้กลับหัว)  c = แสง บน กลาง ล่าง  (~seg*2*(rows) tris)"""
    q = p.rng
    pr = {2: ((0.0, 0.46), (0.96, 0.02), (0.0, -0.56)), 3: ((0.0, 0.46), (0.92, 0.12), (0.74, -0.30), (0.0, -0.58)), 4: ((0.0, 0.46), (0.70, 0.30), (1.0, 0.0), (0.66, -0.36), (0.0, -0.58))}[rows]
    if not down:
        pr = tuple((a, -b) for a, b in pr[::-1])
    ph = q.uniform(0, 360) if ph is None else ph
    Vv, C, idx = [], [], []
    m = len(pr)
    for k, (a, b) in enumerate(pr[::-1]):                     # ล่างขึ้นบน
        cc = lerp(c[2], c[1], min(1, 2 * k / (m - 1))) if k <= (m - 1) / 2 else lerp(c[1], c[0], min(1, 2 * k / (m - 1) - 1))
        if a == 0:
            idx.append([len(Vv)] * seg)
            Vv.append((x + q.uniform(-0.1, 0.1) * r, y + q.uniform(-0.1, 0.1) * r, z + b * h))
            C.append(cc)
            continue
        idx.append(list(range(len(Vv), len(Vv) + seg)))
        for i in range(seg):
            t = math.radians(ph) + TAU * (i + 0.5 * (k % 2)) / seg
            u = r * a * (1 + q.uniform(-jag, jag))
            Vv.append((x + u * math.cos(t), y + u * sq * math.sin(t), z + b * h + q.uniform(-jag, jag) * h * 0.6))
            C.append(cc * q.uniform(0.9, 1.06))
    F_, fs = [], []
    for k in range(m - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f = []
            if k % 2 == 0:
                tri = ((idx[k][i], idx[k][j], idx[k + 1][i]), (idx[k][j], idx[k + 1][j], idx[k + 1][i]))
            else:
                tri = ((idx[k][i], idx[k][j], idx[k + 1][j]), (idx[k][i], idx[k + 1][j], idx[k + 1][i]))
            for t in tri:
                if len(set(t)) == 3:
                    f.append(t)
            F_ += f
            fs += [slot if slots is None else slots[(i + k) % len(slots)]] * len(f)
    p.mesh(Vv, F_, slot, ang, C, fs)


def petal3(p, prof, az, slot, inner=None, c=(0.5, 1.0), ci=(0.3, 0.8), bulge=1.07, i0=0, tw=0.0, sh=0.82, skew=0.0):
    """กลีบโค้งห่อรอบแกน z  prof = [(รัศมี, สูง, ครึ่งกว้างองศา), ...] โคน -> ปลาย (กว้าง 0 = แหลม)
    inner = ช่องสีด้านใน เริ่มที่ช่วง i0  c, ci = แสงโคน -> ปลาย ด้านนอก/ใน  tw = บิดรวม (องศา)
    skew = ขอบหนึ่งอยู่ใน อีกขอบอยู่นอก กลีบข้างกันจึงซ้อนแบบใบพัดไม่ทับระนาบเดียวกัน  (4*(n-1) - 2 tris ต่อด้าน)"""
    n = len(prof)
    R = []
    for i, (r, z, w) in enumerate(prof):
        a, w = math.radians(az + tw * i / (n - 1)), math.radians(w)
        r0, r2 = r * (1 - skew), r * (1 + skew)
        R.append(([(r0 * math.cos(a - w), r0 * math.sin(a - w), z), (r * bulge * math.cos(a), r * bulge * math.sin(a), z), (r2 * math.cos(a + w), r2 * math.sin(a + w), z)], w < 1e-5))
    for sl, cc, st, inn in ((slot, c, 0, False), (inner, ci, i0, True)):
        if sl is None:
            continue
        cc = ramp(cc, n)
        for i in range(st, n - 1):
            (A, _), (B, tip) = R[i], R[i + 1]
            for k, sd in ((0, sh), (1, 1.0)):
                q = [A[k], A[k + 1], B[1]] if tip else [A[k], A[k + 1], B[k + 1], B[k]]
                kk = [cc[i] * sd] * 2 + [cc[i + 1] * sd] * (len(q) - 2)
                p.poly(q[::-1] if inn else q, sl, kk[::-1] if inn else kk)


def crown(p, x, y, z, r, h, n, slots, c=(0.45, 0.8, 1.15), sq=1.0, ph=None, layers=None, lean=(0.0, 0.0), top=True, jit=0.10, up=False):
    """พุ่มใบกลับหัว: ใบแหลมซ้อนเป็นชั้นเหมือนเกล็ด ปลายชี้ดิน (n*(2*ชั้น + 1) tris)  slots = ช่องสีวน  c = แสง บน -> ล่าง  up = หงายปกติ"""
    q = p.rng
    ph = q.uniform(0, TAU) if ph is None else math.radians(ph)
    LY = layers or ((0.50, 0.34, 1.02, -0.14), (0.78, 0.06, 0.84, -0.52), (0.50, -0.30, 0.10, -0.92))          # (รัศมีโคน, สูง, รัศมีปลาย, สูงปลาย)
    g = -1.0 if up else 1.0
    P = lambda rr, a, zz: (x + rr * r * math.cos(a) + lean[0] * (0.4 - zz), y + rr * r * sq * math.sin(a) + lean[1] * (0.4 - zz), z + g * zz * h)          # noqa: E731
    k0 = 0
    for k, (r0, z0, r1, z1) in enumerate(LY):
        cc = float(np.interp(k / max(1, len(LY) - 1), (0, 0.5, 1), c))
        o = ph + (math.pi / n) * (k % 2)
        J = [q.uniform(-jit, jit) for _ in range(n)]
        for i in range(n):
            a0, am, a1 = o + TAU * (i - 0.56) / n, o + TAU * i / n, o + TAU * (i + 0.56) / n
            t = P(r1 * (1 + J[i]), am + J[i] * 0.5, z1 * (1 - J[i] * 0.4))
            A, B, C = P(r0, a0, z0), P(r0 * 1.22, am, z0 + 0.03), P(r0, a1, z0)
            s = slots[(i + k0) % len(slots)]
            u = q.uniform(0.88, 1.08) * cc
            for f, w in (((A, t, B), 0.80), ((B, t, C), 1.0)):
                p.poly(f if not up else f[::-1], s, [u * w * 0.55, u * w * 1.1, u * w * 0.75])
        k0 += 1
    if top:
        r0, z0 = LY[0][:2]
        for i in range(n):
            a0, a1 = ph + TAU * (i - 0.5) / n, ph + TAU * (i + 0.5) / n
            f = (P(r0 * 1.1, a0, z0 + 0.01), P(r0 * 1.1, a1, z0 + 0.01), P(0.02, 0, z0 + 0.20))
            p.poly(f if not up else f[::-1], slots[i % len(slots)], c[0] * 0.8)


def cage(p, R, H, n, w, slot, tw=60.0, spans=4, c=1.0, both=True, z1=1.0, miss=(), z0=-1.0):
    """กระเปาะสานโปร่ง: ซี่ไขว้สองทาง เห็นสองด้าน (4*spans tris ต่อซี่)  กลางที่ z = 0 สูง ±H  z0, z1 = ตัดปลายล่าง/บน (สัดส่วน)"""
    for d in ((1, -1) if both else (1,)):
        for i in range(n):
            if (d, i) in miss:
                continue
            L = []
            for k in range(spans + 1):
                t = z0 + (z1 - z0) * k / spans
                rr = max(0.04, math.sqrt(max(0.0, 1 - abs(t) ** 2.3))) * R * (1.0 if d > 0 else 0.955)
                a = math.radians(360 * i / n + d * tw * t + (0 if d > 0 else 180 / n))
                h = w * 0.5 * (0.55 + 0.45 * rr / R) / max(rr, w)
                L.append(((rr * math.cos(a - h), rr * math.sin(a - h), t * H), (rr * math.cos(a + h), rr * math.sin(a + h), t * H)))
            for k in range(spans):
                p.poly([L[k][0], L[k][1], L[k + 1][1], L[k + 1][0]], slot, c * (1.0 if d > 0 else 0.72), True)


def trumpet(p, x, y, h, r, slot, inner, lean=(0.0, 0.0), seg=6, c=1.0, dark=None, ph=0.0, core=None):
    """เห็ดปากแตรหงายขึ้น (ป่ากลับหัว ดอกเห็ดก็กลับด้าน) ข้างในเรืองแสง (9*seg tris)"""
    R = [(0.24 * r, 0.0), (0.17 * r, 0.42), (0.34 * r, 0.72), (1.0 * r, 1.0)]
    secs = []
    for q, t in R:
        o = V([x + lean[0] * t * t, y + lean[1] * t * t, h * t])
        secs.append([tuple(o + V([q * math.cos(ph + TAU * i / seg), q * math.sin(ph + TAU * i / seg), (0.05 * h * (1 if i % 2 else -0.4)) if t == 1.0 else 0])) for i in range(seg)])
    p.loft(secs, [slot, slot if dark is None else dark], angle=50, c=[0.55 * c, 0.8 * c, 1.0 * c, 1.1 * c])
    b = (x + lean[0] * 0.62, y + lean[1] * 0.62, h * 0.76)
    lip = secs[-1]
    mid = [tuple(V(b) * 0.45 + V(q) * 0.55 - V([0, 0, h * 0.03])) for q in lip]
    for i in range(seg):
        j = (i + 1) % seg
        k = 1.0 if i % 2 else 0.8
        p.poly([lip[i], lip[j], mid[j], mid[i]], inner, [0.16 * k, 0.16 * k, 0.62 * k, 0.62 * k])
        p.poly([mid[i], mid[j], b], inner if core is None else core, [0.62 * k, 0.62 * k, 1.0])


# ================================================================ ลายปูนปั้นและกระเบื้อง
_KM = ((0.00, 0.00), (0.17, 0.20), (0.24, 0.45), (0.12, 0.70), (-0.03, 0.90), (0.01, 1.12), (0.17, 1.25))          # เปลวหลัก ปลายสะบัด
_KW = (0.75, 1.00, 0.92, 0.72, 0.52, 0.30, 0.0)
_KS = (((0.19, 0.24), (0.38, 0.30), (0.48, 0.46), (0.42, 0.66)), ((0.20, 0.56), (0.35, 0.66), (0.40, 0.82), (0.32, 0.98)), ((0.02, 0.08), (-0.18, 0.12), (-0.28, 0.28), (-0.17, 0.42), (-0.06, 0.34)))


def flame(p, x, z, s, slot, rot=0.0, y=-0.01, w=0.20, c=1.0, mx=False, side=(0, 1, 2), hi=None, two=False):
    """กนกเปลวเขียนเอง (ลายพืช ไม่มีรูปสัตว์หรือคน) โคนที่ (x, z) สูงราว s  rot = องศาเอียงตามเข็ม  (12 + ~6 ต่อกลีบข้าง tris)"""
    cs, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def T(q):
        u, v = (-q[0] if mx else q[0]) * s, q[1] * s
        return (x + u * cs + v * sn, z - u * sn + v * cs)
    stroke(p, [T(q) for q in _KM], w * s, slot, y, c=c, taper=list(_KW))
    for i in side:
        q = _KS[i]
        stroke(p, [T(k) for k in q], w * s * 0.72, slot, y + 0.003, c=c * 0.88, taper=[0.85] + [0.9 - 0.75 * k / (len(q) - 1) for k in range(1, len(q) - 1)] + [0.0])
    if hi is not None:                                        # เส้นขลิบกลางเปลว
        stroke(p, [T(q) for q in _KM[:5]], w * s * 0.28, hi, y - 0.006, c=c, taper=[0.2, 1.0, 1.0, 0.7, 0.0])


def ogee(w, z0, zs, zt, n=5):
    """เส้นซุ้มยอดแหลมเขียนเอง ครึ่งกว้าง w ฐาน z0 ไหล่ zs ยอด zt  คืนจุดจากขวาล่างขึ้นยอดแล้วลงซ้าย"""
    h = zt - zs
    R = [(w, z0), (w, zs), (w * 0.94, zs + h * 0.26), (w * 0.74, zs + h * 0.48), (w * 0.44, zs + h * 0.62), (w * 0.17, zs + h * 0.76), (0.0, zt)]
    return R + [(-a, b) for a, b in R[-2::-1]]


def ringframe(p, inner, outer, y0, y1, slot, edge=None, lip=None, c=1.0, back=0.0, close=False, ci=0.55, skip=()):
    """กรอบช่องเปิด: หน้ากรอบที่ y0 ระหว่างเส้นนอก/ใน + ขอบในลึกถึง y1 + ขอบนอกกลับไปที่ผนัง back  (6 tris ต่อช่วง)"""
    n = len(inner)
    for i in range(n if close else n - 1):
        if i in skip:
            continue
        j = (i + 1) % n
        a, b, A, B = inner[i], inner[j], outer[i], outer[j]
        p.poly([(A[0], y0, A[1]), (B[0], y0, B[1]), (b[0], y0, b[1]), (a[0], y0, a[1])], slot, c)
        p.poly([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], slot if edge is None else edge, [c, c, c * ci, c * ci])
        if lip is not None:
            p.poly([(B[0], y0, B[1]), (A[0], y0, A[1]), (A[0], back, A[1]), (B[0], back, B[1])], lip, c * 0.9)


def stars(p, pts, r, slot, y, c=1.0):
    """ดาวสี่แฉกแบบเพชร (2 tris ต่อดวง) pts = (x, z) หรือ (x, z, ตัวคูณขนาด)"""
    for i, q in enumerate(pts):
        k = r * (q[2] if len(q) > 2 else 1.0)
        fill(p, [(q[0] - k * 0.55, q[1]), (q[0], q[1] - k), (q[0] + k * 0.55, q[1]), (q[0], q[1] + k)], slot, c * (1.0 if i % 3 else 0.6), y)


def shards(p, cx, cz, r0, r1, n, slots, y=-0.004, a0=0.0, a1=360.0, gap=0.10, miss=(), c=(0.8, 1.0), jit=0.05):
    """กระเบื้องแตกเรียงเป็นวง (2 tris ต่อชิ้น)"""
    q = p.rng
    for i in range(n):
        if i in miss:
            continue
        u, v = a0 + (a1 - a0) * (i + gap / 2) / n, a0 + (a1 - a0) * (i + 1 - gap / 2) / n
        g = (r1 - r0) * gap * 0.5
        P = [(r0 + g, u), (r1 - g + q.uniform(-jit, jit) * (r1 - r0), u), (r1 - g + q.uniform(-jit, jit) * (r1 - r0), v), (r0 + g, v)]
        fill(p, [(cx + e * math.cos(math.radians(t)), cz + e * math.sin(math.radians(t))) for e, t in P], slots[i % len(slots)], q.uniform(*c), y)


def petal2(cx, cz, r0, r1, a, half, bulge=1.0, tip=0.10):
    """กลีบบัวแบนบนพื้น: จากรัศมี r0 ถึง r1 กลางที่มุม a กว้างครึ่ง half องศา  คืนเส้นรอบรูปทวนเข็ม (จุดปลายแหลม)"""
    f = ((0.0, 0.62), (0.28, 0.98 * bulge), (0.58, 1.0 * bulge), (0.82, 0.62), (1.0, 0.0))
    R, L = [], []
    for t, k in f:
        q = r0 + (r1 - r0) * t
        d = math.radians(half * k)
        t0 = math.radians(a)
        R.append((cx + q * math.cos(t0 - d), cz + q * math.sin(t0 - d)))
        L.append((cx + q * math.cos(t0 + d), cz + q * math.sin(t0 + d)))
    return R + L[-2::-1]


def cloth(p, a, b, L, slot, n=4, m=2, sway=0.06, c=1.0, two=True, slots=None, notch=0.5, y=None, seed=None):
    """ผ้าห้อยจากแนว a-b ยาว L ชายขาดเป็นแฉก (n ช่องกว้าง m ช่องสูง)  L รายการ = ยาวไม่เท่ากันต่อจุด"""
    q = p.rng
    a, b = np.asarray(a, float), np.asarray(b, float)
    nrm = unit(np.cross(b - a, V([0, 0, 1.0])))              # หันออกหน้าเมื่อ a ซ้าย b ขวา
    LL = ramp(L, n + 1)
    G = []
    for k in range(m + 1):
        row = []
        for i in range(n + 1):
            t = i / n
            w = (sway * math.sin(i * 2.4 + k * 1.1) + sway * 0.5 * math.sin(k * 2.0 + i)) * (k / m) ** 0.7
            row.append(a + (b - a) * t + nrm * w - V([0, 0, LL[i] * k / m * (1.0 if k < m else (1.0 if i % 2 else 1 - notch * q.uniform(0.15, 0.40)))]))
        G.append(row)
    for k in range(m):
        for i in range(n):
            s = slot if slots is None else slots[i % len(slots)]
            u = c * (1.0 if i % 2 else 0.80)
            f0, f1 = 1.0 - 0.12 * k, 1.0 - 0.12 * (k + 1)
            p.poly([tuple(G[k + 1][i]), tuple(G[k + 1][i + 1]), tuple(G[k][i + 1]), tuple(G[k][i])], s, [u * f1, u * f1, u * f0, u * f0], two)


# ================================================================ ใต้น้ำ (kit_S)
def tongue(p, x, y, z, r, h, slot, seg=4, bend=(0.0, 0.0), c=(0.5, 1.0, 0.7), ph=None, curl=0.0):
    """ลิ้นไฟเรียว (3*seg tris) โคนมืด กลางสว่าง  curl > 0 = เพิ่มข้อกลางให้ปลายสะบัด (5*seg tris)"""
    q = p.rng
    ph = q.uniform(0, TAU) if ph is None else ph
    R = [(0.0, 0.62, 0.0, 0.0), (0.30, 1.0, 0.2, 0.0)] + ([(0.62, 0.62, 0.45, curl)] if curl else [])
    secs = [[(x + bend[0] * b + k * r + r * w * math.cos(ph + TAU * i / seg), y + bend[1] * b + r * w * math.sin(ph + TAU * i / seg), z + h * t) for i in range(seg)] for t, w, b, k in R]
    cc = [c[0], c[1]] + ([lerp(c[1], c[2], 0.35)] if curl else [])
    t = (x + bend[0] - curl * r * 0.6, y + bend[1], z + h)
    for i in range(seg):
        j = (i + 1) % seg
        k = 1.0 if i % 2 else 0.78
        for a, b, u, v in zip(secs, secs[1:], cc, cc[1:]):
            p.poly([a[i], a[j], b[j], b[i]], slot, [u * k, u * k, v * k, v * k])
        p.poly([secs[-1][i], secs[-1][j], t], slot, [cc[-1] * k, cc[-1] * k, c[2] * k])


def fire(p, x, y, z, r, h, slots, k=1.0, seg=4, small=3, curl=0.0):
    """กองไฟใต้น้ำ: เปลวนอกแดงเข้ม เปลวกลางส้ม แกนร้อน + ลิ้นเล็ก  slots = (นอก, กลาง, แกน)"""
    q = p.rng
    for i in range(small):
        a = TAU * (i + 0.3) / small
        d = r * 0.62
        tongue(p, x + d * math.cos(a), y + d * math.sin(a), z, r * 0.40, h * q.uniform(0.45, 0.68), slots[0], 3, (d * 0.30 * math.cos(a), d * 0.30 * math.sin(a)), (0.6 * k, 0.95 * k, 0.55 * k))
    tongue(p, x, y, z, r * 0.62, h, slots[1], seg, (r * 0.26, -r * 0.05), (0.50 * k, 1.0 * k, 0.60 * k), None, curl)
    tongue(p, x - r * 0.10, y - r * 0.50, z, r * 0.30, h * 0.56, slots[2], 3, (0.0, 0.0), (0.7 * k, 1.0 * k, 0.6 * k))


def chain(p, a, b, n, r, slot, sag=0.0, c=1.0, thick=0.42, flat=0.34):
    """โซ่ n ข้อ (8 tris ต่อข้อ) สลับตั้งฉาก"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = lambda t: a + (b - a) * t - V([0, 0, sag * 4 * t * (1 - t)])          # noqa: E731
    P = [f(i / n) for i in range(n + 1)]
    for i in range(n):
        u, v = P[i], P[i + 1]
        d = unit(v - u)
        R = S.basis_from_dir(d).astype(float)
        L = float(np.linalg.norm(v - u))
        x, y = (R[:, 0], R[:, 1]) if i % 2 else (R[:, 1], R[:, 0])
        m = (u + v) / 2
        e = L * 0.12
        Q = [m - d * (L / 2 + e), m + x * r, m + y * r * flat, m - x * r, m - y * r * flat, m + d * (L / 2 + e)]
        if i % 2 == 0:
            Q = [Q[0], Q[1], Q[4], Q[3], Q[2], Q[5]]
        F_ = [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)]
        p.mesh([tuple(k) for k in Q], F_, slot, 20, c * (1.0 if i % 2 else 0.78))


def flatchain(p, a, b, n, w, slot, hole=None, sag=0.0, c=1.0, out=(0, -1, 0)):
    """โซ่แบนหน้าผนัง: ข้อหน้าตรงมีรู สลับข้อหันข้าง (~4 tris ต่อข้อ)  a, b = (x, y, z)  out = ทิศที่หันออก"""
    a, b, o = np.asarray(a, float), np.asarray(b, float), unit(out)
    P = [a + (b - a) * i / n - V([0, 0, sag * 4 * (i / n) * (1 - i / n)]) for i in range(n + 1)]
    for i in range(n):
        u, v = P[i], P[i + 1]
        L = float(np.linalg.norm(v - u))
        d = (v - u) / L
        s = unit(np.cross(d, o))
        e = d * L * 0.17
        if i % 2 == 0:
            q = [u - e, u + e * 1.1 + s * w * 0.5, v - e * 1.1 + s * w * 0.5, v + e, v - e * 1.1 - s * w * 0.5, u + e * 1.1 - s * w * 0.5]
            p.poly([tuple(t) for t in q], slot, [c, c, c * 1.15, c * 1.15, c * 0.8, c * 0.8])
            if hole is not None:
                m = (u + v) / 2 + o * 0.006
                p.poly([tuple(t) for t in (m - d * L * 0.34, m + s * w * 0.20, m + d * L * 0.34, m - s * w * 0.20)], hole, 1.0)
        else:
            q = [u - e + s * w * 0.16, v + e + s * w * 0.16, v + e - s * w * 0.16, u - e - s * w * 0.16]
            p.poly([tuple(t + o * 0.012) for t in q], slot, [c * 1.2, c * 1.2, c * 0.9, c * 0.9])


def orb(p, x, y, z, r, slot, seg=6, c=(0.20, 0.45, 1.0, 0.6), rz=1.0, ang=80.0):
    """ลูกแก้วกลม (6*seg tris)  c = แสง ก้น ล่าง กลาง บน"""
    p.lathe([(0, -r * rz), (r * 0.76, -r * 0.65 * rz), (r, 0.0), (r * 0.76, r * 0.65 * rz), (0, r * rz)], slot, seg, (x, y, z), caps=(False, False), angle=ang, c=[c[0], lerp(c[0], c[1], 0.7), c[1], c[2], c[3]])


def kelp(p, x, y, z, L, w, slot, n=4, sway=0.12, az=0.0, c=1.0, two=True, lean=(0.0, 0.0), ph=None, tipc=1.1):
    """สาหร่ายแผ่นยาวพลิ้วขึ้น (2n - 1 tris ต่อด้าน)  L ติดลบ = ห้อยลง"""
    q = p.rng
    ph = q.uniform(0, TAU) if ph is None else ph
    a = math.radians(az)
    u, v = V([math.cos(a), math.sin(a), 0]), V([-math.sin(a), math.cos(a), 0])
    M_ = []
    for i in range(n + 1):
        t = i / n
        o = V([x + lean[0] * t, y + lean[1] * t, z + L * t]) + u * sway * math.sin(ph + t * 4.2) * t ** 0.6 + v * sway * 0.6 * math.cos(ph + t * 3.3) * t
        M_.append((o, w * 0.5 * (0.7 + 0.5 * math.sin(math.pi * min(1, t * 1.15))) * (1 - t ** 3)))
    for i in range(n):
        (a0, w0), (b0, w1) = M_[i], M_[i + 1]
        k = [lerp(0.55, tipc, i / n) * c, lerp(0.55, tipc, (i + 1) / n) * c]
        if i == n - 1:
            t = [tuple(a0 - u * w0), tuple(a0 + u * w0), tuple(b0)]
            cc = [k[0], k[0], k[1]]
        else:
            t = [tuple(a0 - u * w0), tuple(a0 + u * w0), tuple(b0 + u * w1), tuple(b0 - u * w1)]
            cc = [k[0], k[0], k[1], k[1]]
        if L < 0:
            t, cc = t[::-1], cc[::-1]
        p.poly(t, slot, cc, two)


def tooth(p, b, d, L, r, slot, seg=5, bend=(0, 0, 0), c=(0.7, 1.0, 1.1), n=2, root=None):
    """เขี้ยว/งาโค้งปลายแหลม (seg*(2n - 1) tris)"""
    b, d, e = np.asarray(b, float), unit(d), np.asarray(bend, float)
    P = [b + d * L * t + e * t * t for t in np.linspace(0, 1, n + 1)]
    R = [r * (1 - t) ** 0.75 for t in np.linspace(0, 1, n + 1)]
    R[-1] = 0.0
    T = tangents(np.array(P))
    ref = V([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else V([0, 1.0, 0])
    x = unit(np.cross(ref, T[0]))
    Vv, C, F_ = [], [], []
    for i in range(n):
        x = unit(x - T[i] * (x @ T[i]))
        y = np.cross(T[i], x)
        for j in range(seg):
            a = TAU * j / seg
            Vv.append(tuple(P[i] + (x * math.cos(a) + y * math.sin(a)) * R[i]))
            C.append(lerp(c[0], c[1], i / max(1, n - 1)))
    Vv.append(tuple(P[-1]))
    C.append(c[2])
    fs = []
    for i in range(n - 1):
        for j in range(seg):
            q = (j + 1) % seg
            F_.append((i * seg + j, i * seg + q, (i + 1) * seg + q, (i + 1) * seg + j))
            fs.append(slot if root is None or i else root)
    for j in range(seg):
        F_.append(((n - 1) * seg + j, (n - 1) * seg + (j + 1) % seg, n * seg))
        fs.append(slot)
    p.mesh(Vv, F_, slot, 32, C, fs)


def rib(p, pts, r, slot, n=6, seg=4, sq=0.62, c=None, ang=30.0, tip=True, **k):
    """ซี่โครงโค้งเรียว (2*seg*n tris)"""
    R = list(r) if hasattr(r, "__len__") else [r, r * 0.95, r * 0.7, 0.02 if tip else r * 0.5]
    limb(p, pts, R, slot, seg, n, ang=ang, c=c, sq=sq, **k)


def vertebra(p, z, r, h, slot, dark, spin=0.0, seg=7, c=1.0, disc=0.10, arms=((0, 1.0, 0.50), (128, 0.72, 0.08), (232, 0.72, 0.08)), sq=(1, 1)):
    """กระดูกสันหลังยักษ์ 1 ข้อ: หมอนรองคล้ำ + ลำข้อคอด + ปีกกระดูก (seg*8 + seg - 2 + 12 ต่อปีก tris) ฐานที่ z
    arms = (มุม, ยาวเทียบ r, ปลายเชิดเทียบ h)"""
    with p.at(0, 0, z, rz=spin):
        if disc:
            p.lathe([(r * 0.80, -disc), (r * 0.80, 0.02)], dark, seg, caps=(False, False), angle=30, c=0.55 * c, sq=sq)
        p.lathe([(r * 0.97, 0.0), (r * 0.70, h * 0.42), (r * 0.98, h * 0.90), (r * 0.82, h)], slot, seg, caps=(True, False), angle=34, c=[0.62 * c, 0.80 * c, 1.0 * c, 0.75 * c], sq=sq)
        for a, L, up in arms:
            w = r * (0.20 + 0.08 * L)
            with p.at(rz=a):
                lo, t = h * 0.42, h * (0.42 + up)
                A = [(r * 0.55, -w, lo - w * 1.1), (r * 0.55, w, lo - w * 1.1), (r * 0.55, w * 0.5, lo + w * 1.7), (r * 0.55, -w * 0.5, lo + w * 1.7)]
                m, q = r * (0.62 + L * 0.72), lo + (t - lo) * 0.55
                B = [(m, -w * 0.62, q - w * 0.62), (m, w * 0.62, q - w * 0.62), (m - r * 0.03, w * 0.42, q + w * 0.85), (m - r * 0.03, -w * 0.42, q + w * 0.85)]
                p.loft([A, B], slot, angle=22, c=[0.70 * c, 1.0 * c])
                spike(p, B, (r * (0.72 + L * 1.25), 0.0, t + w * 0.25), slot, True, (1.0 * c, 1.12 * c), 22)


_WV = ((-0.62, 0.0), (-0.30, 0.10), (-0.02, 0.36), (0.12, 0.66), (0.40, 0.80), (0.62, 0.62), (0.56, 0.38), (0.36, 0.34))          # คลื่นม้วนเขียนเอง


def wave(p, x, z, s, slot, y=-0.01, c=1.0, w=0.20, mx=False, sub=True):
    """คลื่นม้วนหนึ่งลูก กว้างราว 1.3s สูง 0.8s (14 + 6 tris)"""
    g = -1 if mx else 1
    T = lambda q: (x + g * q[0] * s, z + q[1] * s)          # noqa: E731
    stroke(p, [T(q) for q in _WV], w * s, slot, y, c=c, taper=[0.0, 0.8, 1.15, 1.05, 0.95, 0.80, 0.55, 0.0])
    if sub:
        stroke(p, [T(q) for q in ((-0.10, 0.02), (0.14, 0.16), (0.34, 0.10), (0.62, 0.0))], w * s * 0.7, slot, y + 0.003, c=c * 0.85, taper=[0.0, 1.0, 0.9, 0.0])


def waveband(p, x0, x1, z, h, n, slot, y=-0.01, c=1.0, line=None, lw=0.05, mx=False):
    """แถบลายคลื่นต่อเนื่อง n ลูก สูง h + เส้นขอบบนล่าง"""
    w = (x1 - x0) / n
    s = min(h / 0.86, w / 1.18)
    for i in range(n):
        wave(p, x0 + (i + 0.5) * w, z, s, slot, y, c * (1.0 if i % 2 else 0.86), mx=mx, sub=s > 0.3)
    if line is not None:
        for zz in (z - lw, z + h):
            fill(p, [(x0, zz), (x1, zz), (x1, zz + lw), (x0, zz + lw)], line, c, y)


def backdrop(p, rows, X, slot, y):
    """ฉากหลังไล่สีเอง: rows = [(z, (r, g, b)), ...] ล่างขึ้นบน ระบายบนช่องเรืองแสงสีขาวนวล (สีจุดเป็นเลขเชิงเส้น)"""
    for (z0, c0), (z1, c1) in zip(rows, rows[1:]):
        for a, b in zip(X, X[1:]):
            p.poly([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], slot, [c0, c0, c1, c1])


# ---------------------------------------------------------------- ชิ้นใหญ่ของ kit_S
_CR = ((-0.72, 0.0), (0.66, 0.0), (0.36, 0.07), (0.17, 0.22), (0.14, 0.40), (0.26, 0.54), (0.44, 0.53), (0.68, 0.32), (0.63, 0.60), (0.44, 0.80), (0.14, 0.87), (-0.15, 0.70), (-0.37, 0.33))          # คลื่นม้วนแบบแผ่นเดียว ปลายงุ้ม


def crest(p, x, z, s, slot, y=-0.01, c=1.0, mx=False, cb=0.6):
    """คลื่นม้วนแผ่นเดียวราคาถูก (11 tris) กว้าง 1.38s สูง 0.87s"""
    g = -1 if mx else 1
    fill(p, [(x + g * a * s, z + b * s) for a, b in _CR], slot, [c * (cb + (1 - cb) * b / 0.88) for _, b in _CR], y)


def crests(p, x0, x1, z, s, n, slot, y=-0.01, c=1.0, mx=False, skip=()):
    for i in range(n):
        if i not in skip:
            crest(p, x0 + (x1 - x0) * (i + 0.5) / n, z, s, slot, y, c * (1.0 if i % 2 else 0.85), mx)


def merlon(p, x, z, w, h, slot, edge, y0=-0.10, y1=0.18, c=1.0, cut=None, sides=True):
    """ใบบังกำแพงเมืองยอดแหลมโค้ง (~19 tris)  cut = บิ่นยอด  sides = False: แผ่นหน้าอย่างเดียว (7 tris)"""
    o = [(-0.5, 0.0), (0.5, 0.0), (0.5, 0.42), (0.42, 0.62), (0.18, 0.78), (0.0, 1.0), (-0.18, 0.78), (-0.42, 0.62), (-0.5, 0.42)]
    if cut:
        o = [q for i, q in enumerate(o) if i not in cut]
    P = [(x + a * w, z + b * h) for a, b in o]
    p.prism(P, y0, y1, slot, edge, skip=(0,), c=c, sides=sides)


def bricks(p, x0, x1, z0, z1, n, slots, y=0.0, bw=0.44, bh=0.17, d=0.014, c=(0.75, 1.2), avoid=None, hole=None):
    """อิฐโผล่สุ่ม n ก้อนบนแนวก่อจริง (2 tris ต่อก้อน)  avoid = ฟังก์ชัน(x, z) ที่ห้ามวาง  hole = ช่องสีของอิฐที่หลุด"""
    q, used, k = p.rng, set(), 0
    nz, nx = max(1, int((z1 - z0) / bh)), max(1, int((x1 - x0) / bw))
    for _ in range(n * 12):
        if k >= n:
            break
        i, j = q.randrange(nx), q.randrange(nz)
        x = x0 + (i + 0.5 + 0.25 * (1 if j % 2 else -1)) * (x1 - x0) / nx
        z = z0 + (j + 0.5) * (z1 - z0) / nz
        if (i, j) in used or x - bw * 0.48 < x0 or x + bw * 0.48 > x1 or (avoid and avoid(x, z)):
            continue
        used.add((i, j))
        a, b = bw * 0.47, bh * 0.44
        if hole is not None and k % 6 == 5:
            p.rect(x - a, x + a, z - b, z + b, hole, y - d * 0.5, 1.0)
        else:
            u = q.uniform(*c)
            p.rect(x - a, x + a, z - b, z + b, slots[k % len(slots)], y - d, [u * 0.8, u * 0.8, u, u])
        k += 1


SKULL = ((0.00, 0.50, 0.60, 0.72, 0.12), (0.10, 0.56, 0.68, 0.82, 0.04), (0.24, 0.47, 0.90, 0.78, 0.02), (0.37, 0.35, 0.60, 0.60, 0.0), (0.56, 0.245, 0.40, 0.46, 0.03), (0.74, 0.22, 0.33, 0.39, 0.0), (0.88, 0.275, 0.35, 0.43, -0.04), (1.00, 0.16, 0.17, 0.24, 0.0))          # (ระยะ, ครึ่งกว้าง, สูงสัน, สูงกลาง, แนวฟัน)


def skull(p, L, W, H, slots, eye=None, teeth=9, tl=0.22, jaw=None, tseg=4, tn=1, c=1.0, eyec=1.0, jawteeth=None, fine=True):
    """กะโหลกจระเข้โบราณ จะงอยชี้ −Y ฐานหลังอยู่ที่ y = 0 แนวฟันที่ z = 0  slots = (กระดูก, กระดูกคล้ำ, โพรง, ฟัน)
    jaw = องศาอ้าของขากรรไกรล่าง (None = ไม่มี)  (~130 + 8*teeth*tn tris, กราม ~100)"""
    B, D, G, T = slots
    q = p.rng
    K = SKULL if fine else [SKULL[i] for i in (0, 2, 3, 4, 6, 7)]
    U = ((1.0, 0.0), (1.02, 0.5), (0.60, 1.0), (0.0, None), (-0.60, 1.0), (-1.02, 0.5), (-1.0, 0.0))

    def sec(k):
        t, w, h, hc, zb = k
        return [(u * w * W, -L * t, (hc if v is None else zb + (h - zb) * v) * H) for u, v in U]
    secs = [sec(k) for k in K]
    p.loft(secs, [D, B, B, B, B, D], closed=False, angle=24, c=[0.70 * c] + [1.0 * c] * (len(K) - 2) + [0.9 * c])
    p.poly(secs[0][::-1], D, 0.55 * c)
    p.poly(secs[-1], B, 0.9 * c)
    for a, b in zip(secs, secs[1:]):                          # เพดานปาก
        p.poly([a[6], a[0], b[0], b[6]], D, 0.40 * c)

    def on(t, u, e=0.012):
        """จุดบนผิวกะโหลก t = ตามยาว  u = -1..1 ข้ามหน้าตัด"""
        T_ = [k[0] for k in K]
        i = min(len(K) - 2, max(0, int(np.searchsorted(T_, t) - 1)))
        f = (t - T_[i]) / (T_[i + 1] - T_[i])
        s = (1 - u) * 3
        j = min(5, int(s))
        g = s - j
        A, C = V(secs[i][j]) * (1 - g) + V(secs[i][j + 1]) * g, V(secs[i + 1][j]) * (1 - g) + V(secs[i + 1][j + 1]) * g
        P0 = A * (1 - f) + C * f
        n = unit(np.cross(V(secs[i][j + 1]) - V(secs[i][j]), V(secs[i + 1][j]) - V(secs[i][j])))
        return tuple(P0 + n * e * L)

    def patch(pts, slot, cc, e=0.012):
        P0 = [V(on(t, u, e)) for t, u in pts]
        n = np.zeros(3)
        for i in range(1, len(P0) - 1):
            n += np.cross(P0[i] - P0[0], P0[i + 1] - P0[0])
        out = V(on(sum(t for t, _ in pts) / len(pts), sum(u for _, u in pts) / len(pts), e + 0.1)) - V(on(sum(t for t, _ in pts) / len(pts), sum(u for _, u in pts) / len(pts), e))
        P0 = [tuple(a) for a in P0]
        if n @ out < 0:
            P0, cc = P0[::-1], cc[::-1] if isinstance(cc, list) else cc
        p.poly(P0, slot, cc)
    for sg in (-1, 1):                                        # เบ้าตา (สองระนาบชนกันที่สันหน้าตัด) ช่องขมับ ช่องข้างจะงอย รูจมูก
        for o, cc in ((((0.24, 0.355), (0.24, 0.655), (0.315, 0.655), (0.358, 0.52), (0.335, 0.365)), (1.0, 0.85, 0.5, 0.4, 0.6)), (((0.24, 0.655), (0.24, 0.355), (0.198, 0.37), (0.168, 0.50), (0.190, 0.645)), (0.85, 1.0, 0.6, 0.4, 0.5))):
            patch([(t, sg * u) for t, u in o], G, 1.0, 0.008)
            if eye is not None:
                q_ = [(0.24 + (t - 0.24) * 0.66, sg * (0.505 + (u - 0.505) * 0.66)) for t, u in o]
                patch(q_, eye, [k * eyec for k in cc], 0.013)
        if fine:
            patch([(t, sg * u) for t, u in ((0.115, 0.10), (0.11, 0.28), (0.16, 0.31), (0.205, 0.22), (0.17, 0.09))], G, 1.0, 0.008)
            patch([(t, sg * u) for t, u in ((0.385, 0.74), (0.42, 0.83), (0.55, 0.81), (0.52, 0.72))], G, 1.0, 0.008)
            patch([(t, sg * u) for t, u in ((0.90, 0.06), (0.905, 0.22), (0.955, 0.20), (0.945, 0.05))], G, 1.0, 0.008)
        for i in range(teeth):
            t = 0.40 + 0.57 * i / max(1, teeth - 1)
            b = V(on(t, sg * 1.0, 0.0))
            k = (1.0, 0.62, 0.85, 1.25, 0.70, 0.95, 0.65, 1.35, 0.9, 0.7, 1.1)[i % 11] * tl * H
            tooth(p, b + V([-sg * 0.02 * W, 0, 0.03 * H]), (sg * 0.16, -0.10, -1.0), k + 0.03 * H, k * 0.30, T, tseg, (0, 0, 0), (0.7 * c, 1.0 * c, 1.1 * c), tn)
    if jaw is not None:
        with p.at(0, -0.02 * L, 0.02 * H, rx=jaw):
            for sg in (-1, 1):
                J = [(sg * 0.50 * W, 0.06 * L, 0.02 * H), (sg * 0.46 * W, -0.22 * L, -0.10 * H), (sg * 0.29 * W, -0.52 * L, -0.12 * H), (sg * 0.205 * W, -0.80 * L, -0.13 * H), (sg * 0.03 * W, -0.985 * L, -0.12 * H)]
                rr = (0.10, 0.17, 0.12, 0.11, 0.09)
                S_ = []
                for (x, y, z), r in zip(J, rr):
                    w = 0.055 * W
                    S_.append([(x - w * 0.7, y, z - r * H), (x + w * 0.7, y, z - r * H), (x + w, y, z + r * H * 0.7), (x - w, y, z + r * H * 0.7)])
                p.loft(S_, [D, B, B, B], closed=True, caps=(D, B), angle=24, c=[0.8 * c, 0.95 * c, 0.95 * c, 0.95 * c, 0.9 * c])
                m = teeth if jawteeth is None else jawteeth
                for i in range(m):
                    t = 0.42 + 0.52 * (i + 0.5) / m
                    x = float(np.interp(t, [0.22, 0.52, 0.80, 0.985], [0.46, 0.29, 0.205, 0.03])) * W * sg
                    k = (0.9, 1.2, 0.7, 1.0, 0.65, 1.3)[i % 6] * tl * H * 0.9
                    tooth(p, (x, -t * L, -0.07 * H), (sg * 0.10, -0.05, 1.0), k + 0.03 * H, k * 0.30, T, tseg, (0, 0, 0), (0.7 * c, 1.0 * c, 1.1 * c), tn)

    return on


def skullband(p, on, t, w, slot, c=1.0, e=0.010):
    """ผ้าพันรอบจะงอยกะโหลก (12 tris)  on = ค่าที่ skull คืนมา  t = ตำแหน่งตามยาว  w = ครึ่งความกว้าง (ส่วนของ L)"""
    f = lambda t_, u: (V(on(t_, max(-1.0, u - 0.02), e)) + V(on(t_, min(1.0, u + 0.02), e))) / 2          # noqa: E731
    U = [1 - j / 3 for j in range(7)]
    for a, b in zip(U, U[1:]):
        q = [f(t - w, a), f(t + w, a), f(t + w, b), f(t - w, b)]
        m = (a + b) / 2
        if np.cross(q[1] - q[0], q[2] - q[0]) @ (V(on(t, m, e + 0.1)) - V(on(t, m, e))) < 0:
            q = q[::-1]
        p.poly([tuple(k) for k in q], slot, c)


def hull(p, L, B, D, slots, n=7, bow=0.9, stern=0.45, inner=True, skip=(), iskip=(), rake=0.18, c=1.0, half=False):
    """ท้องเรือไม้ตามแกน X (หัวเรือ +X) กราบที่ z = 0 กระดูกงูที่ z = -D  slots = (ใน, กราบ, ท้อง)
    bow, stern = ความเชิดหัว/ท้าย (ส่วนของ D)  skip = (ช่วง, แถบ) ที่กระดานหลุด  (8n + 8n + 4n tris)"""
    I, A, K = slots
    S_, R_ = [], []
    for i in range(n + 1):
        t = i / n
        u = 2 * t - 1 if not half else t
        w = B * 0.5 * max(0.0, 1 - abs(u) ** 2.6) ** 0.75
        w = max(w, 0.02 * B)
        zt = D * (bow * max(0, u) ** 2.4 + stern * max(0, -u) ** 2.4)
        zk = -D * (1 - 0.92 * abs(u) ** 3.2) + zt * 0.55
        x = L * (t - 0.5) + rake * D * max(0, u) ** 3
        S_.append([(x, w, zt), (x, w * 0.86, lerp(zt, zk, 0.45)), (x, 0.0, zk), (x, -w * 0.86, lerp(zt, zk, 0.45)), (x, -w, zt)])
        g = 0.88
        R_.append([(x, -w * g, zt), (x, -w * 0.72, lerp(zt, zk, 0.42)), (x, 0.0, lerp(zk, zt, 0.10)), (x, w * 0.72, lerp(zt, zk, 0.42)), (x, w * g, zt)])
    cl = list(c) if hasattr(c, "__len__") else [c] * (n + 1)
    p.loft([s[::-1] for s in S_], [A, K, K, A], closed=False, angle=26, c=cl, skip={(i, 3 - k) for i, k in skip})
    if inner:
        p.loft([s[::-1] for s in R_], I, closed=False, angle=26, c=[k * 0.6 for k in cl], skip={(i, 3 - k) for i, k in iskip})
        for i in range(n):                                    # ขอบกราบ
            for sg, a, b in ((1, S_, R_), (-1, S_, R_)):
                o0, o1 = (a[i][0], a[i + 1][0]) if sg > 0 else (a[i][4], a[i + 1][4])
                i0, i1 = (b[i][4], b[i + 1][4]) if sg > 0 else (b[i][0], b[i + 1][0])
                f = [o0, i0, i1, o1]
                p.poly(f if sg > 0 else f[::-1], A, 1.15 * (c if not hasattr(c, "__len__") else 1.0))
    return S_


def bowlfire(p, x, y, z, r, slot, fslots, k=1.0, seg=7, legs=0, lh=0.0, small=3, h=2.1, rim=None, fseg=4, curl=0.0):
    """กระถางไฟ: อ่างโลหะ + เปลวไฟ (+ ขา)  (~seg*4 + ไฟ 12*4+9*(small + 1))"""
    p.lathe([(r * 0.34, 0.0), (r * 0.86, r * 0.34), (r, r * 0.72), (r * 0.80, r * 0.62)], slot, seg, (x, y, z), caps=(True, False), angle=30, fslots=[slot, slot if rim is None else rim, slot], c=[0.6, 0.9, 1.1, 0.7])
    p.lathe([(r * 0.82, r * 0.60), (0, r * 0.80)], fslots[0], seg, (x, y, z), caps=(False, False), angle=30, c=[0.25 * k, 0.75 * k])
    fire(p, x, y, z + r * 0.62, r * 0.92, r * h, fslots, k, fseg, small, curl)
    for i in range(legs):
        a = TAU * (i + 0.25) / legs
        c_, s_ = math.cos(a), math.sin(a)
        p.tube([(x + r * 0.70 * c_, y + r * 0.70 * s_, z + r * 0.30), (x + r * 0.42 * c_, y + r * 0.42 * s_, z - lh * 0.45), (x + r * 1.02 * c_, y + r * 1.02 * s_, z - lh)], r * 0.085, slot, 3, c=1.3)
