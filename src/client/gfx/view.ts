/** ตัววาดภาพ: WebGL + ปรับภาพ + ระดับคุณภาพ */
import * as THREE from 'three';
import type { Mood } from './mood.ts';
import { Post } from './post.ts';
import { initToon, outlineShared, toonShared } from './toon.ts';

export type Tier = 'low' | 'mid' | 'high';
export interface Quality { tier: Tier; /** พิกเซลต่อจุดสูงสุด */ dpr: number; samples: number; levels: number; bloom: boolean; far: number; weather: number; outline: boolean; parts: number }
export const QUALITY: Record<Tier, Quality> = {
  low: { tier: 'low', dpr: 1, samples: 0, levels: 3, bloom: true, far: 0.55, weather: 0.35, outline: false, parts: 420 },
  mid: { tier: 'mid', dpr: 1.5, samples: 2, levels: 4, bloom: true, far: 0.8, weather: 0.7, outline: true, parts: 700 },
  high: { tier: 'high', dpr: 2, samples: 4, levels: 5, bloom: true, far: 1, weather: 1, outline: true, parts: 900 },
};
export function guessTier(): Tier {
  const touch = matchMedia('(pointer: coarse)').matches, mem = (navigator as { deviceMemory?: number }).deviceMemory ?? 8, cores = navigator.hardwareConcurrency ?? 4;
  if (touch) return mem <= 4 || cores <= 4 ? 'low' : 'mid';
  return cores <= 4 ? 'mid' : 'high';
}

export class View {
  readonly gl: THREE.WebGLRenderer;
  readonly post: Post;
  readonly cam = new THREE.PerspectiveCamera(58, 1, 0.12, 900);
  readonly fr = new THREE.Frustum();
  q: Quality;
  w = 1; h = 1;
  /** ลดความละเอียดอัตโนมัติเมื่อเครื่องตามไม่ทัน */ scale = 1;
  private pv = new THREE.Matrix4();
  private slow = 0; private fast = 0;
  auto = true;

  constructor(readonly canvas: HTMLCanvasElement, q: Quality) {
    this.gl = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, stencil: false, depth: false, powerPreference: 'high-performance' });
    this.gl.outputColorSpace = THREE.LinearSRGBColorSpace; // Post แปลงแกมมาเอง
    this.gl.info.autoReset = false;
    this.q = q;
    this.post = new Post(this.gl, { samples: q.samples, levels: q.levels, bloom: q.bloom });
    initToon();
    this.resize();
  }
  quality(q: Quality) { this.q = q; this.scale = 1; this.post.configure({ samples: q.samples, levels: q.levels, bloom: q.bloom }); this.resize(); }
  resize() {
    const c = this.canvas, w = c.clientWidth || innerWidth, h = c.clientHeight || innerHeight, r = Math.min(this.q.dpr, devicePixelRatio || 1) * this.scale;
    this.w = w; this.h = h;
    this.gl.setPixelRatio(1); this.gl.setSize(Math.max(4, Math.round(w * r)), Math.max(4, Math.round(h * r)), false);
    this.post.size(this.gl.domElement.width, this.gl.domElement.height);
    this.cam.aspect = w / h; this.cam.updateProjectionMatrix();
    outlineShared.uWidth.value = 0.0022;
  }
  /** เฟรมช้าติดกันนาน → ลดความละเอียดทีละขั้น  เร็วสบาย ๆ → เพิ่มกลับ */
  pace(dt: number) {
    if (!this.auto || document.hidden) return;
    if (dt > 1 / 38) { this.slow += dt; this.fast = 0; } else { this.slow = Math.max(0, this.slow - dt * 0.7); this.fast = dt < 1 / 56 ? this.fast + dt : 0; }
    if (this.slow > 2.5 && this.scale > 0.55) { this.scale = Math.max(0.55, this.scale - 0.12); this.slow = 0; this.resize(); }
    else if (this.fast > 14 && this.scale < 1) { this.scale = Math.min(1, this.scale + 0.12); this.fast = 0; this.resize(); }
  }
  mood(m: Mood) { this.post.mood(m); if (!this.q.bloom) this.post.u.uBloom!.value = 0; }
  aim() { const c = this.cam; c.updateMatrixWorld(); this.pv.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); this.fr.setFromProjectionMatrix(this.pv); }
  draw(scene: THREE.Scene, dt: number) { toonShared.uTime.value += dt; this.gl.info.reset(); this.post.render(scene, this.cam); }
}
