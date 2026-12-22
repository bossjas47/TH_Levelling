"""รวมชิ้นส่วนเป็นโมเดล, ผูกกระดูก, ส่งออก .glb และเรนเดอร์ภาพตรวจงาน"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(__file__))
import sculpt as S  # noqa: E402

F = np.float32
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "art", "out")            # .glb ดิบ -> tools/pack-models.mjs บีบไปที่ public/models
BLEND = os.path.join(ROOT, "art", "blend")
SHOT = os.environ.get("ART_SHOTS", "/tmp/art_shots")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 30
    sc.unit_settings.system = "METRIC"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def palette_image(name, colors):
    """ภาพพาเลต 32x1  colors: dict ช่อง -> '#rrggbb'"""
    img = bpy.data.images.new(name, S.SLOTS, 1, alpha=False)
    px = np.ones((S.SLOTS, 4), F)
    px[:, :3] = 0.5
    for i, h in colors.items():
        px[i, :3] = hex_rgb(h)
    img.pixels.foreach_set(px.reshape(-1))
    img.pack()
    return img


def palette_rows(name, rows):
    """พาเลตหลายแถว (เมือง/ดันเจียน): rows = รายการ dict ช่อง->สี  คืนวัสดุที่หลายโมเดลใช้ร่วมกัน"""
    img = bpy.data.images.new(name, S.SLOTS, len(rows), alpha=False)
    px = np.ones((len(rows), S.SLOTS, 4), F)
    px[:, :, :3] = 0.5
    for r, colors in enumerate(rows):
        for i, h in colors.items():
            px[r, i, :3] = hex_rgb(h)
    img.pixels.foreach_set(px.reshape(-1))
    img.pack()
    m = palette_material(name, {}, img)
    m["rows"] = len(rows)
    return m


def palette_material(name, colors, img=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get("Principled BSDF")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = img or palette_image(name, colors)
    tx.interpolation = "Closest"
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 1.0
    bs.inputs["Metallic"].default_value = 0.0
    return m


class Rig:
    """กระดูก: dict ชื่อ -> (พ่อ, หัว, หาง)  แกน X ของทุกกระดูกพยายามขนานแกน X โลก"""

    def __init__(self, bones, name="Rig"):
        self.bones, self.name = bones, name
        self.rest = {}
        for n, (p, h, t) in bones.items():
            h, t = np.asarray(h, float), np.asarray(t, float)
            y = (t - h) / max(np.linalg.norm(t - h), 1e-9)
            x = np.array([1.0, 0, 0])
            if abs(x @ y) > 0.92:
                x = np.array([0, -1.0, 0])
            x = x - y * (x @ y)
            x /= np.linalg.norm(x)
            z = np.cross(x, y)
            self.rest[n] = np.stack([x, y, z], 1)
        self.obj = None

    def head(self, n):
        return np.asarray(self.bones[n][1], float)

    def tail(self, n):
        return np.asarray(self.bones[n][2], float)

    def build(self):
        arm = bpy.data.armatures.new(self.name)
        ob = bpy.data.objects.new(self.name, arm)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        for n, (p, h, t) in self.bones.items():
            b = arm.edit_bones.new(n)
            b.head, b.tail = Vector(h), Vector(t)
            b.align_roll(Vector(self.rest[n][:, 2]))
            if p:
                b.parent = arm.edit_bones[p]
        bpy.ops.object.mode_set(mode="OBJECT")
        for n in self.bones:       # ใช้ค่าจริงของ Blender เพื่อความตรงกัน
            self.rest[n] = np.array(arm.bones[n].matrix_local.to_3x3())
        arm.display_type = "STICK"
        self.obj = ob
        return ob


class Model:
    def __init__(self, name, palette=None, ao=0.55, ao_scale=1.0, material=None, row=0):
        """palette = dict ช่อง->สี  หรือใช้ material=palette_rows(...) ร่วมกัน พร้อมบอก row"""
        self.name, self.palette = name, palette or {}
        self.material, self.row = material, row
        self.chunks, self.field = [], []
        self.ao, self.ao_scale = ao, ao_scale

    # ---- เพิ่มชิ้นส่วน
    def add(self, ch, bone=None, mir=False, shade=None, auto=False):
        """bone=ชื่อกระดูก (ติดแข็ง), auto=True ให้คำนวณน้ำหนักจากก้อนตัวละคร"""
        if isinstance(ch, S.Sculpt):
            return self.sculpt(ch)
        if bone and not auto:
            if isinstance(bone, dict):
                ch.w = {k: np.full(len(ch.v), v, F) for k, v in bone.items()}
            else:
                ch.w = {bone: np.ones(len(ch.v), F)}
        if shade is not None:
            ch.c = ch.c * F(shade)
        self.chunks.append(ch)
        if mir:
            self.chunks.append(ch.mirrored())
        return self

    def sculpt(self, sc, tris=None, field=True, shade=None):
        ch = sc.mesh()
        if tris and _tri_count(ch.f) > tris:
            ch = _decimate(ch, tris, sc)
        if shade is not None:
            ch.c = ch.c * F(shade)
        self.chunks.append(ch)
        if field:
            self.field.append(sc)
        return self

    def _auto_weights(self, P):
        out = {}
        for s in self.field:
            w = s.weights(P)
            if not w:
                continue
            d = np.exp(-np.maximum(s.dist(P), 0) / 0.03)
            for b, a in w.items():
                a = a * d
                out[b] = np.maximum(out[b], a) if b in out else a
        return out or None

    def _occlusion(self, P, N):
        if not self.field or self.ao <= 0:
            return np.ones(len(P), F)
        occ = np.zeros(len(P), F)
        for h, w in ((0.03, 1.0), (0.07, 0.8), (0.14, 0.6)):
            h *= self.ao_scale
            Q = P + N * h
            d = np.full(len(P), 1e3, F)
            for s in self.field:
                d = np.minimum(d, s.dist(Q))
            occ += w * np.clip((h - d) / h, 0, 1.4)
        return np.clip(1 - self.ao * occ / 1.7, 0.25, 1)

    # ---- รวมร่าง
    def build(self, rig=None, link=True, obj_name=None):
        V, C, faces, slots, LN = [], [], [], [], []
        weights = {}
        off = 0
        total = sum(len(c.v) for c in self.chunks)
        for ch in self.chunks:
            n = len(ch.v)
            vn = ch.n if ch.n is not None else S._vnormals(ch.v, ch.f)
            ao = self._occlusion(ch.v, vn)
            V.append(ch.v)
            C.append(ch.c * ao[:, None])
            w = ch.w
            if rig is not None and not w:
                w = self._auto_weights(ch.v)
            if rig is not None and w:
                for b, a in w.items():
                    if b not in rig.bones:
                        raise KeyError(f"{self.name}: ไม่มีกระดูกชื่อ {b}")
                    weights.setdefault(b, np.zeros(total, F))[off:off + n] = a
            LN.append(_loop_normals(ch, vn))
            for i, f in enumerate(ch.f):
                faces.append(tuple(int(j) + off for j in f))
                slots.append(ch.fslot[i] if ch.fslot else ch.slot)
            off += n
        V, C = np.concatenate(V), np.concatenate(C)
        me = bpy.data.meshes.new(obj_name or self.name)
        me.from_pydata([tuple(map(float, p)) for p in V], [], faces)
        nl = len(me.loops)
        cnt = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("loop_total", cnt)
        if len(cnt) != len(faces):
            raise RuntimeError(f"{self.name}: จำนวนหน้าไม่ตรง {len(cnt)} != {len(faces)}")
        uv = np.empty((nl, 2), F)
        uv[:, 0] = np.repeat((np.asarray(slots, F) + 0.5) / S.SLOTS, cnt)
        rows = self.material["rows"] if self.material else 1
        uv[:, 1] = (self.row + 0.5) / rows
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1))
        ca = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="POINT")
        rgba = np.ones((len(V), 4), F)
        rgba[:, :3] = np.clip(C, 0, 1)
        ca.data.foreach_set("color", rgba.reshape(-1))
        me.color_attributes.active_color = ca
        me.shade_smooth()
        me.normals_split_custom_set([tuple(map(float, n)) for n in np.concatenate(LN)])
        ob = bpy.data.objects.new(obj_name or self.name, me)
        ob.data.materials.append(self.material or palette_material(self.name + "_pal", self.palette))
        if link:
            bpy.context.scene.collection.objects.link(ob)
        if rig is not None:
            _bind(ob, rig, weights, len(V))
        ob["tris"] = _tri_count(faces)
        return ob


def _bind(ob, rig, weights, nv):
    names = list(weights)
    if not names:
        weights = {next(iter(rig.bones)): np.ones(nv, F)}
        names = list(weights)
    W = np.stack([weights[n] for n in names])
    if len(names) > 4:
        cut = np.sort(W, 0)[-4]
        W = np.where(W >= cut, W, 0)
    tot = W.sum(0)
    lost = tot < 1e-6
    W = W / np.maximum(tot, 1e-6)
    W = np.where(W < 0.02, 0, W)
    W = W / np.maximum(W.sum(0), 1e-6)
    if lost.any():
        W[0, lost] = 1
    for n, w in zip(names, W):
        vg = ob.vertex_groups.new(name=n)
        q = np.round(w * 100).astype(int)
        for lv in np.unique(q):
            if lv > 0:
                vg.add([int(i) for i in np.nonzero(q == lv)[0]], float(lv) / 100, "REPLACE")
    ob.parent = rig.obj
    md = ob.modifiers.new("Armature", "ARMATURE")
    md.object = rig.obj


def _tri_count(faces):
    return int(sum(len(f) - 2 for f in faces))


def _loop_normals(ch, vn):
    if ch.n is not None:
        return np.concatenate([ch.n[list(f)] for f in ch.f]) if ch.f else np.zeros((0, 3), F)
    V = ch.v
    nf = len(ch.f)
    FN = np.zeros((nf, 3))
    for i, f in enumerate(ch.f):
        p = V[list(f)]
        q = np.roll(p, -1, 0)
        n = np.array([((p[:, 1] - q[:, 1]) * (p[:, 2] + q[:, 2])).sum(),
                      ((p[:, 2] - q[:, 2]) * (p[:, 0] + q[:, 0])).sum(),
                      ((p[:, 0] - q[:, 0]) * (p[:, 1] + q[:, 1])).sum()])
        FN[i] = n
    ln = np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-12)
    U = FN / ln
    adj = [[] for _ in range(len(V))]
    for i, f in enumerate(ch.f):
        for j in f:
            adj[j].append(i)
    cs = math.cos(math.radians(ch.angle))
    out = []
    for i, f in enumerate(ch.f):
        for j in f:
            a = np.asarray(adj[j])
            k = a[U[a] @ U[i] >= cs]
            n = FN[k].sum(0)
            m = np.linalg.norm(n)
            out.append(n / m if m > 1e-12 else U[i])
    return np.asarray(out, F)


def _decimate(ch, tris, sc):
    me = bpy.data.meshes.new("tmp")
    me.from_pydata([tuple(map(float, p)) for p in ch.v], [], ch.f)
    ob = bpy.data.objects.new("tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("d", "DECIMATE")
    md.ratio = tris / _tri_count(ch.f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg).to_mesh()
    P = np.empty(len(ev.vertices) * 3, F)
    ev.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    faces = [tuple(p.vertices) for p in ev.polygons]
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    N = sc.grad(P)
    P = P - N * np.clip(sc.dist(P), -sc.voxel, sc.voxel)[:, None]
    return S.Chunk(P, faces, ch.slot, sc.grad(P), weights=sc.weights(P))


# ---------------------------------------------------------------- ส่งออก
def export_glb(path, objects=None, anims=True, extras=False, pack=True):
    """ส่งออก path (หรือชื่อโมเดลล้วน ๆ) แล้วบีบไปที่ public/models ให้อัตโนมัติ  คืนขนาดไบต์หลังบีบ"""
    if not path.endswith(".glb"):
        path = os.path.join(OUT, path + ".glb")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (objects or bpy.context.scene.objects):
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True,
        export_apply=False, export_texcoords=True, export_normals=True, export_tangents=False,
        export_materials="EXPORT", export_image_format="AUTO", export_vertex_color="ACTIVE",
        export_all_vertex_colors=False, export_extras=extras,
        export_animations=anims, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_optimize_animation_size=True, export_optimize_animation_keep_anim_armature=False,
        export_def_bones=False, export_skins=True, export_morph=False, export_cameras=False, export_lights=False)
    if not pack:
        return os.path.getsize(path)
    import subprocess
    r = subprocess.run(["node", os.path.join(ROOT, "tools", "pack-models.mjs"), path], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    return os.path.getsize(os.path.join(ROOT, "public", "models", os.path.basename(path)))


def write_meta(name, meta):
    """ค่าที่เกมต้องใช้ (จังหวะโดน ระยะ ความเร็วเดินที่เท้าไม่ลื่น) -> art/meta/<name>.json"""
    import json
    d = os.path.join(ROOT, "art", "meta")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name + ".json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
        f.write("\n")


def save_blend(name):
    os.makedirs(BLEND, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, name + ".blend"), compress=True)


# ---------------------------------------------------------------- ภาพตรวจงาน (Workbench ~1 วินาที/ภาพ)
def shot(name, target=(0, 0, 0.9), dist=3.2, yaw=25, pitch=8, size=(420, 560), lens=60, bg=(0.17, 0.17, 0.2)):
    """yaw 0 = มองด้านหน้า, 90 = ซ้ายของตัวละคร, 180 = ด้านหลัง"""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE"
    sh.show_cavity = False
    sh.show_shadows = True
    sh.shadow_intensity = 0.35
    sh.show_object_outline = True
    sh.object_outline_color = (0.02, 0.01, 0.04)
    sh.background_type = "VIEWPORT"
    sh.background_color = bg
    sc.display.render_aa = "8"
    sc.view_settings.view_transform = "Standard"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.color = bg
    cam = bpy.data.objects.get("ShotCam")
    if cam is None:
        cam = bpy.data.objects.new("ShotCam", bpy.data.cameras.new("ShotCam"))
        sc.collection.objects.link(cam)
    cam.data.lens = lens
    a, p = math.radians(yaw), math.radians(pitch)
    t = Vector(target)
    d = Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
    cam.location = t + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = 2000
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    os.makedirs(SHOT, exist_ok=True)
    fp = os.path.join(SHOT, name + ".png")
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    return fp
