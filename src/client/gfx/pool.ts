/** แผนที่แสงไฟของฉาก: วาดดวงไฟทุกดวงเป็นวงบนภาพเดียวแล้วทุกวัสดุอ่านสีจากตรงนั้น (ไฟร้อยดวงในราคาไฟดวงเดียว) */
import * as THREE from 'three';
import { toonShared } from './toon.ts';

export interface Lamp { x: number; z: number; r: number; color: string; k?: number }

const c0 = new THREE.Color();
export class PoolMap {
  readonly tex: THREE.CanvasTexture;
  /** จุดแสงเล็ก ๆ ไว้ทำเงาสะท้อนยาวบนพื้นเปียก */ readonly dots: THREE.CanvasTexture;
  readonly box: THREE.Vector4;
  private a: CanvasRenderingContext2D;
  private b: CanvasRenderingContext2D;
  private k: number;

  constructor(readonly x0: number, readonly z0: number, readonly w: number, readonly h: number, size = 512, dotSize = 1024) {
    const mk = (s: number) => { const c = document.createElement('canvas'); c.width = s; c.height = Math.max(16, Math.round((s * h) / w)); const g = c.getContext('2d')!; g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.globalCompositeOperation = 'lighter'; return g; };
    this.a = mk(size); this.b = mk(dotSize);
    this.k = size / w;
    this.box = new THREE.Vector4(x0, z0, 1 / w, 1 / h);
    this.tex = tex(this.a.canvas); this.dots = tex(this.b.canvas);
  }
  add(l: Lamp) {
    c0.set(l.color);
    c0.getHSL(hsl); // สีจัดขึ้นเล็กน้อย: แสงบนพื้นเข้มกว่าตัวหลอด
    c0.setHSL(hsl.h, Math.min(1, hsl.s * 1.15), Math.min(0.62, hsl.l));
    const s = `${Math.round(c0.r * 255)},${Math.round(c0.g * 255)},${Math.round(c0.b * 255)}`, I = l.k ?? 0.62;
    const px = (l.x - this.x0) * this.k, pz = (l.z - this.z0) * this.k, r = l.r * this.k;
    const g = this.a.createRadialGradient(px, pz, 0, px, pz, r);
    g.addColorStop(0, `rgba(${s},${I})`); g.addColorStop(0.28, `rgba(${s},${I * 0.72})`); g.addColorStop(0.6, `rgba(${s},${I * 0.24})`); g.addColorStop(1, `rgba(${s},0)`);
    this.a.fillStyle = g;
    this.a.fillRect(px - r, pz - r, r * 2, r * 2);
    const q = this.b.canvas.width / this.w, dx = (l.x - this.x0) * q, dz = (l.z - this.z0) * q, d = Math.max(1.6, 0.6 * q);
    const e = this.b.createRadialGradient(dx, dz, 0, dx, dz, d);
    e.addColorStop(0, `rgba(${s},1)`); e.addColorStop(0.5, `rgba(${s},0.7)`); e.addColorStop(1, `rgba(${s},0)`);
    this.b.fillStyle = e; this.b.fillRect(dx - d, dz - d, d * 2, d * 2);
  }
  /** ใช้แผนที่นี้กับทุกวัสดุ */
  use(gain: number) {
    this.tex.needsUpdate = true; this.dots.needsUpdate = true;
    toonShared.uPool.value = this.tex; toonShared.uPoolBox.value.copy(this.box); toonShared.uPoolGain.value = gain;
  }
  dispose() {
    if (toonShared.uPool.value === this.tex) { const t = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); t.needsUpdate = true; toonShared.uPool.value = t; }
    this.tex.dispose(); this.dots.dispose();
  }
}
const hsl = { h: 0, s: 0, l: 0 };
function tex(c: HTMLCanvasElement) {
  const t = new THREE.CanvasTexture(c);
  t.flipY = false; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  return t;
}
