/** ตัววาดภาพ: WebGL + ปรับภาพ + ระดับคุณภาพ */
import * as THREE from 'three';
import type { Mood } from './mood.ts';
import { Pace } from './pace.ts';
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
  /** วัดเฟรมเรตและคุมความละเอียด (มือถือไม่ลดความคมเพื่อไล่เกิน 60 จะได้ไม่ร้อน) */ readonly pace = new Pace(matchMedia('(pointer: coarse)').matches ? 60 : 120);
  private pv = new THREE.Matrix4(); private on = ''; private sync: WebGLSync | null = null; private syncAt = 0;

  constructor(readonly canvas: HTMLCanvasElement, q: Quality) {
    this.gl = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, stencil: false, depth: false, powerPreference: 'high-performance' });
    this.gl.outputColorSpace = THREE.LinearSRGBColorSpace; // Post แปลงแกมมาเอง
    this.gl.info.autoReset = false;
    this.q = q;
    this.post = new Post(this.gl, { samples: q.samples, levels: q.levels, bloom: q.bloom });
    initToon();
    this.screen(); this.resize();
  }
  quality(q: Quality) { this.q = q; this.pace.reset(); this.post.configure({ samples: q.samples, levels: q.levels, bloom: q.bloom }); this.resize(); }
  resize() {
    const c = this.canvas, w = c.clientWidth || innerWidth, h = c.clientHeight || innerHeight, d = Math.min(this.q.dpr, devicePixelRatio || 1), r = d * this.pace.scale;
    this.pace.keen = d > 1.3 ? 0.7 : 0.82; // จอพิกเซลหยาบเห็นความเบลอง่ายกว่า
    this.w = w; this.h = h;
    this.gl.setPixelRatio(1); this.gl.setSize(Math.max(4, Math.round(w * r)), Math.max(4, Math.round(h * r)), false);
    this.post.size(this.gl.domElement.width, this.gl.domElement.height);
    this.cam.aspect = w / h; this.cam.updateProjectionMatrix();
    outlineShared.uWidth.value = 0.0022;
  }
  /** ย้ายไปจออื่นแล้วหรือไม่ ถ้าใช่ให้วัดรีเฟรชใหม่ */
  screen() { const k = `${screen.width}x${screen.height}@${devicePixelRatio}`; if (k === this.on) return; if (this.on) this.pace.reset(true); this.on = k; }
  /** หน้าต่างเปลี่ยนขนาด */
  moved() { this.screen(); this.pace.fresh(); this.resize(); }
  /** ปักหมุดท้ายงานของเฟรมนี้ไว้ถามว่าการ์ดจอวาดเสร็จหรือยัง (ใช้เฉพาะตอนไม่จำกัดเฟรมเรต) */
  mark() { const g = this.gl.getContext() as WebGL2RenderingContext; if (this.sync) g.deleteSync(this.sync); this.sync = g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE, 0); this.syncAt = performance.now(); g.flush(); }
  /** การ์ดจอว่างแล้ว วาดเฟรมใหม่ได้โดยงานไม่กองจนภาพหน่วง */
  ready() { const g = this.gl.getContext() as WebGL2RenderingContext, s = this.sync; if (!s) return true; if (g.getSyncParameter(s, g.SYNC_STATUS) !== g.SIGNALED && performance.now() - this.syncAt < 250) return false; g.deleteSync(s); this.sync = null; return true; }
  mood(m: Mood) { this.post.mood(m); if (!this.q.bloom) this.post.u.uBloom!.value = 0; }
  aim() { const c = this.cam; c.updateMatrixWorld(); this.pv.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); this.fr.setFromProjectionMatrix(this.pv); }
  draw(scene: THREE.Scene, dt: number) { toonShared.uTime.value += dt; this.gl.info.reset(); this.post.render(scene, this.cam); }
}
