/** ตัวละครผู้เล่น: เลือกชิ้นส่วนจากไฟล์โมเดลมารวมเป็นเมชเดียว เปลี่ยนสีผ่านพาเลต แล้วเล่นท่าทางด้วยโครงกระดูกเดียวกันทุกอาชีพ */
import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { ACCS, AURAS, CLOTHS, HAIRS, type Look, SKINS } from '../../shared/data/look.ts';
import { loadModel } from './assets.ts';
import { faceTexture } from './face.ts';
import { type FxUniforms, fxUniforms, outlineMaterial, toonMaterial } from './toon.ts';

/** ชิ้นส่วนทั้งหมดของอาชีพหนึ่ง (รวมของส่วนกลาง) */
export interface PlayerKit {
  id: string;
  root: THREE.Bone;
  order: string[];
  parts: Map<string, THREE.SkinnedMesh>;
  clips: Map<string, THREE.AnimationClip>;
  pal: Uint8ClampedArray;
}

function palettePixels(map: THREE.Texture | null): Uint8ClampedArray {
  const c = document.createElement('canvas');
  c.width = 32; c.height = 1;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.imageSmoothingEnabled = false;
  if (map?.image) g.drawImage(map.image as CanvasImageSource, 0, 0, 32, 1);
  return g.getImageData(0, 0, 32, 1).data;
}

const kits = new Map<string, Promise<PlayerKit>>();
export function loadKit(cls: string): Promise<PlayerKit> {
  let p = kits.get(cls);
  if (!p) {
    p = (async () => {
      const files: GLTF[] = await Promise.all([loadModel('player_base'), ...(cls === 'casual' ? [] : [loadModel(`player_${cls}`)])]);
      const parts = new Map<string, THREE.SkinnedMesh>();
      const clips = new Map<string, THREE.AnimationClip>();
      let root: THREE.Bone | null = null;
      let order: string[] = [];
      let pal: Uint8ClampedArray | null = null;
      for (const f of files) {
        f.scene.traverse((o) => {
          const m = o as THREE.SkinnedMesh;
          if (m.isSkinnedMesh) {
            parts.set(m.name, m);
            if (!root) { order = m.skeleton.bones.map((b) => b.name); root = m.skeleton.bones.find((b) => !(b.parent as THREE.Bone | null)?.isBone) ?? null; }
            if (m.name.startsWith('outfit') || !pal) pal = palettePixels((m.material as THREE.MeshStandardMaterial).map);
          }
        });
        for (const a of f.animations) clips.set(a.name, a);
      }
      if (!root || !pal) throw new Error(`player_${cls}: ไม่มีโครงกระดูก`);
      return { id: cls, root, order, parts, clips, pal };
    })();
    kits.set(cls, p);
    p.catch(() => kits.delete(cls));
  }
  return p;
}

/** รวมเมชหลายชิ้นที่ใช้กระดูกชุดเดียวกัน */
function merge(kit: PlayerKit, names: string[]): THREE.BufferGeometry | null {
  const list = names.map((n) => kit.parts.get(n)).filter((m): m is THREE.SkinnedMesh => !!m);
  if (!list.length) return null;
  let nv = 0, ni = 0;
  for (const m of list) { nv += m.geometry.getAttribute('position').count; ni += m.geometry.index!.count; }
  const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), smo = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), col = new Uint8Array(nv * 4), si = new Uint8Array(nv * 4), sw = new Float32Array(nv * 4);
  const idx = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni);
  let v = 0, k = 0;
  for (const m of list) {
    const g = m.geometry, n = g.getAttribute('position').count;
    const p = g.getAttribute('position'), no = g.getAttribute('normal'), sm = g.getAttribute('aSmooth'), u = g.getAttribute('uv'), c = g.getAttribute('color'), a = g.getAttribute('skinIndex'), w = g.getAttribute('skinWeight');
    const remap = m.skeleton.bones.map((b) => Math.max(0, kit.order.indexOf(b.name)));
    for (let i = 0; i < n; i++) {
      const o = v + i;
      pos[o * 3] = p.getX(i); pos[o * 3 + 1] = p.getY(i); pos[o * 3 + 2] = p.getZ(i);
      nor[o * 3] = no.getX(i); nor[o * 3 + 1] = no.getY(i); nor[o * 3 + 2] = no.getZ(i);
      smo[o * 3] = sm.getX(i); smo[o * 3 + 1] = sm.getY(i); smo[o * 3 + 2] = sm.getZ(i);
      uv[o * 2] = u.getX(i); uv[o * 2 + 1] = u.getY(i);
      for (let j = 0; j < 4; j++) {
        col[o * 4 + j] = c && j < 3 ? Math.round(c.getComponent(i, j) * 255) : 255;
        si[o * 4 + j] = remap[a.getComponent(i, j)] ?? 0;
        sw[o * 4 + j] = w.getComponent(i, j);
      }
    }
    const ix = g.index!;
    for (let i = 0; i < ix.count; i++) idx[k++] = ix.getX(i) + v;
    v += n;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  g.setAttribute('aSmooth', new THREE.BufferAttribute(smo, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.BufferAttribute(col, 4, true));
  g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4));
  g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  return g;
}

const hexTo = (px: Uint8ClampedArray, slot: number, hex: string) => {
  const n = Number.parseInt(hex.slice(1), 16);
  px[slot * 4] = n >> 16; px[slot * 4 + 1] = (n >> 8) & 255; px[slot * 4 + 2] = n & 255; px[slot * 4 + 3] = 255;
};

export function lookPalette(kit: PlayerKit, look: Look): THREE.DataTexture {
  const px = new Uint8ClampedArray(kit.pal);
  hexTo(px, 0, SKINS[look.skin]![0]); hexTo(px, 1, SKINS[look.skin]![1]);
  hexTo(px, 2, HAIRS[look.hair]![0]); hexTo(px, 3, HAIRS[look.hair]![1]); hexTo(px, 4, HAIRS[look.tip]![0]);
  hexTo(px, 5, CLOTHS[look.main]![0]); hexTo(px, 6, CLOTHS[look.main]![1]);
  hexTo(px, 7, CLOTHS[look.sub]![0]); hexTo(px, 8, CLOTHS[look.sub]![1]); hexTo(px, 13, CLOTHS[look.sub]![0]);
  hexTo(px, 24, AURAS[look.aura]!.hex); hexTo(px, 25, AURAS[look.aura]!.soft);
  const t = new THREE.DataTexture(new Uint8Array(px.buffer as ArrayBuffer), 32, 1);
  t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

/** โซ่กระดูกที่สะบัดตามแรง (ผม ชายผ้า ผ้าพันคอ) */
interface Spring { bones: THREE.Bone[]; px: number; pz: number; vx: number; vz: number; k: number; damp: number; gain: number; maxBack: number }

export class Avatar {
  readonly group = new THREE.Group();
  readonly fx: FxUniforms = fxUniforms();
  readonly wfx: FxUniforms = fxUniforms();
  readonly bones = new Map<string, THREE.Bone>();
  readonly aura = new THREE.Color();
  look: Look;
  private skeleton: THREE.Skeleton;
  private rootBone: THREE.Bone;
  private mixer: THREE.AnimationMixer;
  private act: THREE.AnimationAction | null = null;
  private meshes: THREE.Object3D[] = [];
  private springs: Spring[] = [];
  private face: THREE.CanvasTexture | null = null;
  private faceMat: THREE.MeshToonMaterial | null = null;
  private blinkAt = 2;
  private exprHold = 0;
  private expr = 0;
  private last = new THREE.Vector3();
  private vel = new THREE.Vector3();
  private lastYaw = 0;
  clip = '';
  weaponShown = 1;
  private headY: number | null = null;

  constructor(readonly kit: PlayerKit, look: Look, private opt: { outline?: boolean; face?: number; weapon?: boolean } = {}) {
    this.look = look;
    this.rootBone = kit.root.clone(true) as THREE.Bone;
    this.rootBone.traverse((b) => this.bones.set(b.name, b as THREE.Bone));
    this.group.add(this.rootBone);
    this.group.updateMatrixWorld(true);
    const list = kit.order.map((n) => this.bones.get(n)!);
    this.skeleton = new THREE.Skeleton(list);
    this.mixer = new THREE.AnimationMixer(this.group);
    for (const [names, k, damp, gain, maxBack] of [[['hair1', 'hair2'], 60, 7, 0.10, 1.1], [['coat1', 'coat2'], 46, 6, 0.13, 1.25], [['scarf1', 'scarf2'], 40, 5, 0.15, 1.35]] as const) {
      const bs = names.map((n) => this.bones.get(n)).filter((b): b is THREE.Bone => !!b);
      if (bs.length) this.springs.push({ bones: bs, px: 0, pz: 0, vx: 0, vz: 0, k, damp, gain, maxBack });
    }
    this.dress(look);
  }

  /** ประกอบร่างใหม่ตามค่าแต่งตัว */
  dress(look: Look) {
    this.look = look;
    for (const m of this.meshes) {
      m.removeFromParent();
      const me = m as THREE.Mesh;
      me.geometry?.dispose();
      (me.material as THREE.Material)?.dispose();
    }
    this.meshes = [];
    const bt = look.body ? 'b' : 'a';
    const parts = [`head_${bt}`, `outfit_${this.kit.id}_${bt}`];
    if (look.back > 0 || look.bang > 0) parts.push('hair_cap');
    if (look.bang > 0) parts.push(`bang_${look.bang}`);
    if (look.back > 0) parts.push(`back_${look.back}`);
    if (look.acc > 0) parts.push(`acc_${ACCS[look.acc]}`);
    const pal = lookPalette(this.kit, look);
    this.aura.set(AURAS[look.aura]!.hex);
    this.fx.uAura.value.copy(this.aura);
    this.wfx.uAura.value.copy(this.aura);
    this.skin(merge(this.kit, parts), pal, this.fx);
    const w = [...this.kit.parts.keys()].filter((n) => n.startsWith('weapon'));
    if (w.length && this.opt.weapon !== false) this.skin(merge(this.kit, w), pal, this.wfx, true);
    // หน้า
    this.face?.dispose();
    this.face = faceTexture(look, this.opt.face ?? 512);
    this.face.repeat.set(0.5, 0.5);
    const src = this.kit.parts.get(`face_${bt}`);
    if (src) {
      const g = merge(this.kit, [`face_${bt}`])!;
      const uv = g.getAttribute('uv') as THREE.BufferAttribute;
      for (let i = 0; i < uv.count; i++) uv.setY(i, uv.getY(i));
      const mat = toonMaterial({ map: this.face, fx: this.fx, transparent: true, face: true });
      mat.polygonOffset = true; mat.polygonOffsetFactor = -2; mat.polygonOffsetUnits = -2; mat.depthWrite = false;
      this.faceMat = mat;
      const m = new THREE.SkinnedMesh(g, mat);
      m.bind(this.skeleton, new THREE.Matrix4());
      m.frustumCulled = false; m.renderOrder = 1;
      this.group.add(m); this.meshes.push(m);
    }
    this.setExpr(0);
  }

  private skin(g: THREE.BufferGeometry | null, pal: THREE.Texture, fx: FxUniforms, weapon = false) {
    if (!g) return;
    const add = (mat: THREE.Material) => {
      const m = new THREE.SkinnedMesh(g, mat);
      m.bind(this.skeleton, new THREE.Matrix4());
      m.frustumCulled = false;
      m.userData.weapon = weapon;
      this.group.add(m); this.meshes.push(m);
      return m;
    };
    add(toonMaterial({ map: pal, fx }));
    if (this.opt.outline !== false) add(outlineMaterial({ fx }));
  }

  /** 0 ปกติ 1 หลับตา 2 ปลดพลัง 3 ยิ้ม */
  private setExpr(n: number) {
    this.expr = n;
    this.face?.offset.set((n % 2) * 0.5, Math.floor(n / 2) * 0.5);
    if (this.faceMat) this.faceMat.userData.unlit.value = n === 2 ? 1 : 0.42;
  }

  express(n: number, sec: number) {
    this.exprHold = sec;
    this.setExpr(n);
  }

  play(name: string, o: { loop?: boolean; speed?: number; fade?: number; restart?: boolean; hold?: boolean } = {}): number {
    const c = this.kit.clips.get(name) ?? this.kit.clips.get('idle');
    if (!c) return 0;
    if (this.clip === name && !o.restart) {
      if (this.act && o.speed) this.act.timeScale = o.speed;
      return c.duration;
    }
    const fade = o.fade ?? 0.12;
    const prev = this.act;
    // ท่าเดิมเล่นซ้ำ: ใช้สำเนาเพื่อไม่ให้กระตุก
    const a = prev && prev.getClip() === c ? this.mixer.clipAction(this.twin(c)) : this.mixer.clipAction(c);
    a.reset();
    a.setLoop(o.loop === false ? THREE.LoopOnce : THREE.LoopRepeat, Number.POSITIVE_INFINITY);
    a.clampWhenFinished = true;
    a.timeScale = o.speed ?? 1;
    a.enabled = true;
    a.setEffectiveWeight(1);
    if (prev && fade > 0) { prev.fadeOut(fade); a.fadeIn(fade); } else if (prev) prev.stop();
    a.play();
    this.act = a;
    this.clip = name;
    return c.duration;
  }

  private twins = new Map<THREE.AnimationClip, THREE.AnimationClip>();
  private twin(c: THREE.AnimationClip) {
    for (const [a, b] of this.twins) { if (a === c) return b; if (b === c) return a; }
    const t = c.clone();
    this.twins.set(c, t);
    return t;
  }

  /** จัดท่านิ่ง ณ เวลาที่กำหนด (ใช้ถ่ายภาพตรวจงาน) */
  pose(name: string, t: number) {
    this.mixer.stopAllAction();
    const c = this.kit.clips.get(name);
    if (!c) return;
    const a = this.mixer.clipAction(c);
    a.reset(); a.setEffectiveWeight(1); a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; a.play();
    this.mixer.setTime(Math.min(t, c.duration - 1e-3));
    this.act = a;
    this.clip = name;
    this.bigHead();
  }

  setWeapon(v: number) {
    this.weaponShown = v;
    this.wfx.uDissolve.value = 1 - v;
    for (const m of this.meshes) if (m.userData.weapon) m.visible = v > 0.01;
  }

  bone(n: string) {
    return this.bones.get(n);
  }

  /** หัวใหญ่กว่าสัดส่วนจริงเล็กน้อยแบบอนิเมะ อ่านสีหน้าได้บนจอมือถือ */
  private bigHead() {
    const h = this.bones.get('head');
    if (!h) return;
    this.headY ??= h.position.y;
    h.scale.setScalar(HEAD);
    h.position.y = this.headY - 0.016;
  }

  update(dt: number) {
    this.mixer.update(dt);
    this.bigHead();
    if (this.fx.uFlash.value > 0) this.fx.uFlash.value = Math.max(0, this.fx.uFlash.value - dt * 7);
    // กะพริบตา
    if (this.exprHold > 0) { this.exprHold -= dt; if (this.exprHold <= 0) this.setExpr(0); }
    else {
      this.blinkAt -= dt;
      if (this.blinkAt < 0) { this.setExpr(this.expr === 1 ? 0 : 1); this.blinkAt = this.expr === 1 ? 0.11 : 1.6 + Math.random() * 3.4; }
    }
    if (dt <= 0) return;
    // แรงลมจากการเคลื่อนที่ -> ผมและชายผ้าสะบัด
    const p = this.group.position, yaw = this.group.rotation.y;
    this.vel.subVectors(p, this.last).divideScalar(dt);
    this.last.copy(p);
    if (this.vel.lengthSq() > 900) this.vel.set(0, 0, 0);
    let dy = yaw - this.lastYaw;
    dy = Math.atan2(Math.sin(dy), Math.cos(dy)) / dt;
    this.lastYaw = yaw;
    const s = Math.sin(yaw), c = Math.cos(yaw);
    const fwd = this.vel.x * s + this.vel.z * c, side = this.vel.x * c - this.vel.z * s;
    for (const q of this.springs) {
      const tx = Math.min(q.maxBack, Math.max(-0.35, fwd * q.gain - this.vel.y * q.gain * 0.5));
      const tz = Math.max(-0.7, Math.min(0.7, -side * q.gain * 0.8 + dy * 0.05));
      const h = Math.min(dt, 1 / 30);
      q.vx += ((tx - q.px) * q.k - q.vx * q.damp) * h; q.px += q.vx * h;
      q.vz += ((tz - q.pz) * q.k - q.vz * q.damp) * h; q.pz += q.vz * h;
      q.bones.forEach((b, i) => {
        const w = i === 0 ? 0.62 : 0.5;
        b.rotateX(-q.px * w * SIGN);
        b.rotateZ(q.pz * w);
      });
    }
  }

  dispose() {
    this.mixer.stopAllAction();
    for (const m of this.meshes) {
      m.removeFromParent();
      (m as THREE.Mesh).geometry?.dispose();
      ((m as THREE.Mesh).material as THREE.Material)?.dispose();
    }
    this.face?.dispose();
    this.skeleton.dispose();
    this.group.removeFromParent();
  }
}
/** ทิศหมุนของกระดูกผ้า (กระดูกชี้ลงจึงกลับด้านแกน) */
const SIGN = -1;
const HEAD = 1.19;
