/** ฝูงตัวละครแบบ instancing: อบท่าทางทุกเฟรมลงเท็กซ์เจอร์ แล้ววาดทุกตัวของชนิดเดียวกันในคำสั่งเดียว */
import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { outlineMaterial, toonMaterial } from './toon.ts';

export interface ClipInfo {
  name: string;
  row: number;
  frames: number;
  dur: number;
}

const FPS = 30;

export class CrowdModel {
  readonly clips = new Map<string, ClipInfo>();
  readonly tex: THREE.DataTexture;
  readonly bones: number;
  readonly geo: THREE.BufferGeometry;
  readonly map: THREE.Texture | null;
  readonly height: number;
  readonly radius: number;
  readonly name: string;

  constructor(name: string, gltf: GLTF) {
    this.name = name;
    const root = gltf.scene;
    let mesh: THREE.SkinnedMesh | null = null;
    root.traverse((o) => {
      if (!mesh && (o as THREE.SkinnedMesh).isSkinnedMesh) mesh = o as THREE.SkinnedMesh;
    });
    if (!mesh) throw new Error(`${name}: ไม่มี SkinnedMesh`);
    const sm = mesh as THREE.SkinnedMesh;
    this.geo = sm.geometry;
    this.map = (sm.material as THREE.MeshStandardMaterial).map;
    const sk = sm.skeleton;
    this.bones = sk.bones.length;
    const mixer = new THREE.AnimationMixer(root);
    let rows = 1;
    const list = gltf.animations.map((a) => {
      const frames = Math.max(1, Math.round(a.duration * FPS)) + 1;
      const c: ClipInfo = { name: a.name, row: rows, frames, dur: a.duration };
      rows += frames;
      this.clips.set(a.name, c);
      return { a, c };
    });
    const W = this.bones * 3;
    const data = new Float32Array(W * rows * 4);
    const m = new THREE.Matrix4();
    const write = (row: number) => {
      root.updateMatrixWorld(true);
      for (let b = 0; b < this.bones; b++) {
        m.multiplyMatrices(sk.bones[b]!.matrixWorld, sk.boneInverses[b]!).multiply(sm.bindMatrix);
        const e = m.elements;
        const o = (row * W + b * 3) * 4;
        data[o] = e[0]!; data[o + 1] = e[4]!; data[o + 2] = e[8]!; data[o + 3] = e[12]!;
        data[o + 4] = e[1]!; data[o + 5] = e[5]!; data[o + 6] = e[9]!; data[o + 7] = e[13]!;
        data[o + 8] = e[2]!; data[o + 9] = e[6]!; data[o + 10] = e[10]!; data[o + 11] = e[14]!;
      }
    };
    write(0);
    for (const { a, c } of list) {
      const act = mixer.clipAction(a);
      act.play();
      for (let f = 0; f < c.frames; f++) {
        mixer.setTime(Math.min(f / FPS, a.duration - 1e-4));
        write(c.row + f);
      }
      act.stop();
      mixer.uncacheClip(a);
    }
    this.tex = new THREE.DataTexture(data, W, rows, THREE.RGBAFormat, THREE.FloatType);
    this.tex.needsUpdate = true;
    // ขนาดจริงจากท่าพัก
    const box = new THREE.Box3();
    const p = this.geo.getAttribute('position');
    const v = new THREE.Vector3();
    const idx = this.clips.get('idle');
    const row = idx ? idx.row : 0;
    const si = this.geo.getAttribute('skinIndex');
    const sw = this.geo.getAttribute('skinWeight');
    for (let i = 0; i < p.count; i += 3) {
      let x = 0, y = 0, z = 0;
      for (let k = 0; k < 4; k++) {
        const w = sw.getComponent(i, k);
        if (w <= 0) continue;
        const o = (row * W + si.getComponent(i, k) * 3) * 4;
        const px = p.getX(i), py = p.getY(i), pz = p.getZ(i);
        x += w * (data[o]! * px + data[o + 1]! * py + data[o + 2]! * pz + data[o + 3]!);
        y += w * (data[o + 4]! * px + data[o + 5]! * py + data[o + 6]! * pz + data[o + 7]!);
        z += w * (data[o + 8]! * px + data[o + 9]! * py + data[o + 10]! * pz + data[o + 11]!);
      }
      box.expandByPoint(v.set(x, y, z));
    }
    this.height = box.max.y;
    this.radius = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) / 2;
  }
}

/** ตัวละครหนึ่งตัวในฝูง (ฝั่งแสดงผล) */
export class CrowdUnit {
  x = 0; y = 0; z = 0; yaw = 0; scale = 1;
  flash = 0; shadow = 0; dissolve = 0; visible = true;
  aura = new THREE.Color(1, 0.63, 0.2);
  clip = 'idle'; time = 0; speed = 1; loop = true;
  prevRow = 0; blend = 1; blendDur = 0.12;
  sx = 1; sy = 1;

  constructor(readonly model: CrowdModel) {}

  play(clip: string, opt: { loop?: boolean; speed?: number; restart?: boolean; fade?: number } = {}) {
    if (!this.model.clips.has(clip)) clip = this.model.clips.has('idle') ? 'idle' : [...this.model.clips.keys()][0]!;
    if (clip === this.clip && !opt.restart) {
      if (opt.speed !== undefined) this.speed = opt.speed;
      return;
    }
    this.prevRow = this.row();
    this.blend = 0;
    this.blendDur = opt.fade ?? 0.12;
    this.clip = clip;
    this.time = 0;
    this.loop = opt.loop ?? true;
    this.speed = opt.speed ?? 1;
  }

  row(): number {
    const c = this.model.clips.get(this.clip);
    if (!c) return 0;
    const f = this.loop ? ((this.time / c.dur) % 1) * (c.frames - 1) : Math.min(this.time / c.dur, 1) * (c.frames - 1);
    return c.row + f;
  }

  get done(): boolean {
    const c = this.model.clips.get(this.clip);
    return !this.loop && !!c && this.time >= c.dur;
  }

  tick(dt: number) {
    this.time += dt * this.speed;
    if (this.blend < 1) this.blend = Math.min(1, this.blend + dt / this.blendDur);
    if (this.flash > 0) this.flash = Math.max(0, this.flash - dt * 7);
  }
}

export class Crowd {
  readonly mesh: THREE.InstancedMesh;
  readonly outline: THREE.InstancedMesh | null;
  readonly units: CrowdUnit[] = [];
  private anim: THREE.InstancedBufferAttribute;
  private fx: THREE.InstancedBufferAttribute;
  private aura: THREE.InstancedBufferAttribute;
  private cap: number;

  constructor(readonly model: CrowdModel, cap = 24, outline = true) {
    this.cap = cap;
    const g = model.geo.clone();
    this.anim = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    this.fx = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    this.aura = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    g.setAttribute('iAnim', this.anim);
    g.setAttribute('iFx', this.fx);
    g.setAttribute('iAura', this.aura);
    const crowd = { tex: { value: model.tex as THREE.Texture }, bones: model.bones };
    this.mesh = new THREE.InstancedMesh(g, toonMaterial({ map: model.map, crowd }), cap);
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    if (outline) {
      this.outline = new THREE.InstancedMesh(g, outlineMaterial({ crowd }), cap);
      this.outline.instanceMatrix = this.mesh.instanceMatrix;
      this.outline.frustumCulled = false;
      this.outline.count = 0;
    } else this.outline = null;
  }

  add(): CrowdUnit {
    const u = new CrowdUnit(this.model);
    this.units.push(u);
    return u;
  }

  remove(u: CrowdUnit) {
    const i = this.units.indexOf(u);
    if (i >= 0) this.units.splice(i, 1);
  }

  get full() {
    return this.units.length >= this.cap;
  }

  /** frustum = ตัดตัวที่อยู่นอกจอออก */
  update(dt: number, cull?: THREE.Frustum) {
    let n = 0;
    const im = this.mesh.instanceMatrix.array as Float32Array;
    const an = this.anim.array as Float32Array;
    const fx = this.fx.array as Float32Array;
    const au = this.aura.array as Float32Array;
    for (const u of this.units) {
      u.tick(dt);
      if (!u.visible || n >= this.cap) continue;
      if (cull) {
        sphere.center.set(u.x, u.y + this.model.height * 0.5 * u.scale, u.z);
        sphere.radius = Math.max(this.model.height, this.model.radius * 2) * u.scale * 0.8;
        if (!cull.intersectsSphere(sphere)) continue;
      }
      const c = Math.cos(u.yaw) * u.scale, s = Math.sin(u.yaw) * u.scale;
      const o = n * 16;
      im[o] = c * u.sx; im[o + 1] = 0; im[o + 2] = -s * u.sx; im[o + 3] = 0;
      im[o + 4] = 0; im[o + 5] = u.scale * u.sy; im[o + 6] = 0; im[o + 7] = 0;
      im[o + 8] = s * u.sx; im[o + 9] = 0; im[o + 10] = c * u.sx; im[o + 11] = 0;
      im[o + 12] = u.x; im[o + 13] = u.y; im[o + 14] = u.z; im[o + 15] = 1;
      const r = u.row();
      const q = n * 4;
      if (u.blend < 1) {
        an[q] = Math.round(r); an[q + 1] = Math.round(u.prevRow); an[q + 2] = 1 - u.blend;
      } else {
        const f = Math.floor(r);
        an[q] = f; an[q + 1] = f + (r > f ? 1 : 0); an[q + 2] = r - f;
      }
      fx[q] = u.flash; fx[q + 1] = u.shadow; fx[q + 2] = u.dissolve; fx[q + 3] = 0;
      au[q] = u.aura.r; au[q + 1] = u.aura.g; au[q + 2] = u.aura.b; au[q + 3] = Math.max(0.6, this.model.height / 1.8);
      n++;
    }
    this.mesh.count = n;
    this.mesh.visible = n > 0;
    if (this.outline) {
      this.outline.count = n;
      this.outline.visible = n > 0;
    }
    if (n) {
      for (const a of [this.mesh.instanceMatrix, this.anim, this.fx, this.aura]) {
        a.clearUpdateRanges();
        a.addUpdateRange(0, n * a.itemSize);
        a.needsUpdate = true;
      }
    }
  }

  dispose() {
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    (this.outline?.material as THREE.Material | undefined)?.dispose();
  }
}

const sphere = new THREE.Sphere();
