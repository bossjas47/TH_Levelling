/** ตัวเลขความเสียหายลอยเหนือหัว: รวมทุกตัวอักษรไว้ในภาพเดียว วาดคำสั่งเดียว */
import * as THREE from 'three';
import { toonShared } from '../gfx/toon.ts';

const WORDS = ['หลบ!', 'หลบสมบูรณ์', 'กันได้!', 'อมตะ', 'ล้มแล้ว', 'เสียหลัก!', 'พลาด', 'จุดอ่อน', 'กันไว้', 'ติดเกราะ'] as const;
export type Word = (typeof WORDS)[number];
const CH = '0123456789+-.KM!';
const W = 1024, H = 320, CW = 64;
interface Num { cells: number[]; ws: number[]; w: number; x: number; y: number; z: number; vx: number; vy: number; t: number; life: number; size: number; r: number; g: number; b: number; pop: number; key: number; sum: number }

export class Numbers {
  readonly mesh: THREE.Mesh;
  private g = new THREE.InstancedBufferGeometry();
  private A: THREE.InstancedBufferAttribute; private B: THREE.InstancedBufferAttribute; private C: THREE.InstancedBufferAttribute;
  private list: Num[] = [];
  constructor(private cap = 220) {
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const x = c.getContext('2d')!;
    x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
    const draw = (s: string, cx: number, cy: number, font: string) => { x.font = font; x.lineWidth = 13; x.strokeStyle = '#000'; x.strokeText(s, cx, cy); x.fillStyle = '#fff'; x.fillText(s, cx, cy); };
    for (let i = 0; i < 16; i++) draw(CH[i]!, i * CW + 32, 34, 'italic 800 58px Kanit, sans-serif');
    WORDS.forEach((w, i) => draw(w, (i % 4) * 256 + 128, 64 + 34 + Math.floor(i / 4) * 80, '700 46px Kanit, sans-serif'));
    const tex = new THREE.CanvasTexture(c); tex.flipY = false; tex.colorSpace = THREE.NoColorSpace; tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter;
    const at = () => { const t = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); t.setUsage(THREE.DynamicDrawUsage); return t; };
    this.A = at(); this.B = at(); this.C = at();
    this.g.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0], 3)); this.g.setIndex([0, 1, 2, 0, 2, 3]);
    this.g.setAttribute('iA', this.A); this.g.setAttribute('iB', this.B); this.g.setAttribute('iC', this.C); this.g.instanceCount = 0;
    const m = new THREE.ShaderMaterial({
      transparent: true, depthTest: false, depthWrite: false, toneMapped: false, fog: false, uniforms: { t: { value: tex }, uTheatre: toonShared.uTheatre },
      // ตัวเลขเหนือหัวบอสตัวสูงถูกกดไว้ใต้แถบชื่อบอส (70 % ของครึ่งจอบน)
      // iA = จุดในโลก + ขนาด  iB = เลื่อนข้าง, กว้าง, ช่องภาพ, จาง  iC = สี
      vertexShader: /* glsl */ `attribute vec4 iA; attribute vec4 iB; attribute vec4 iC; varying vec2 vUv; varying vec4 vC; void main() { float s = iB.z; vec2 o, e; if ( s < 16.0 ) { o = vec2( s * 64.0, 0.0 ); e = vec2( 64.0, 68.0 ); } else { float k = s - 16.0; o = vec2( mod( k, 4.0 ) * 256.0, 64.0 + floor( k / 4.0 ) * 80.0 ); e = vec2( 256.0, 72.0 ); }
  vUv = ( o + vec2( position.x + 0.5, 0.5 - position.y ) * e ) / vec2( ${W}.0, ${H}.0 ); vC = vec4( iC.rgb, iB.w ); vec4 mv = viewMatrix * vec4( iA.xyz, 1.0 ); mv.y = min( mv.y, 0.7 * max( -mv.z, 0.1 ) / projectionMatrix[ 1 ][ 1 ] ); float d = clamp( -mv.z, 4.0, 22.0 ); mv.xy += vec2( iB.x + position.x * iB.y, position.y ) * iA.w * d * 0.07; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: /* glsl */ `varying vec2 vUv; varying vec4 vC; uniform sampler2D t; uniform float uTheatre; void main() { vec4 s = texture2D( t, vUv ); float a = s.a * vC.a * ( 1.0 - uTheatre ); if ( a < 0.02 ) discard; vec3 c = mix( vec3( 0.03, 0.01, 0.04 ), vC.rgb, s.r ); gl_FragColor = vec4( c, a ); }`,
    });
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 20;
  }
  private push(cells: number[], ws: number[], x: number, y: number, z: number, o: { size: number; color: THREE.Color; pop?: number; life?: number; vx?: number; key?: number; sum?: number }) {
    if (this.list.length > 60) this.list.shift();
    this.list.push({ cells, ws, w: ws.reduce((a, b) => a + b, 0), x: x + (Math.random() - 0.5) * 0.7, y, z: z + (Math.random() - 0.5) * 0.7, vx: o.vx ?? (Math.random() - 0.5) * 0.9, vy: 2.3, t: 0, life: o.life ?? 0.85, size: o.size, r: o.color.r, g: o.color.g, b: o.color.b, pop: o.pop ?? 0, key: o.key ?? 0, sum: o.sum ?? 0 });
  }
  /** key = รวมยอดกับตัวเลขก้อนเดิมที่เพิ่งขึ้นไม่เกิน 0.3 วิ (เงาหลายตนรุมตีตัวเดียวกันจะได้ไม่รกจอ) */
  value(v: number, x: number, y: number, z: number, color: THREE.Color, size: number, o: { pop?: number; plus?: boolean; bang?: boolean; key?: number } = {}) {
    const old = o.key ? this.list.find((u) => u.key === o.key && u.t < 0.3) : undefined; if (old) v += old.sum;
    let s = v >= 1e6 ? `${(v / 1e6).toFixed(1)}M` : v >= 1e5 ? `${Math.round(v / 1e3)}K` : `${Math.round(v)}`;
    if (o.plus) s = `+${s}`;
    if (o.bang) s += '!';
    const cells = [...s].map((c) => CH.indexOf(c)), ws = [...s].map((c) => (c === '1' ? 0.5 : c === '.' || c === '!' ? 0.36 : c === 'M' ? 0.82 : 0.6));
    if (old) { old.sum = v; old.cells = cells; old.ws = ws; old.w = ws.reduce((a, b) => a + b, 0); return; }
    this.push(cells, ws, x, y, z, { size, color, pop: o.pop, key: o.key, sum: v });
  }
  word(w: Word, x: number, y: number, z: number, color: THREE.Color, size = 1) { this.push([16 + WORDS.indexOf(w)], [2.6], x, y, z, { size, color, pop: 0.6, life: 1, vx: 0 }); }
  update(dt: number) {
    const A = this.A.array as Float32Array, B = this.B.array as Float32Array, C = this.C.array as Float32Array;
    let n = 0;
    for (let i = 0; i < this.list.length; i++) {
      const u = this.list[i]!;
      u.t += dt;
      if (u.t > u.life) { this.list.splice(i--, 1); continue; }
      u.x += u.vx * dt; u.y += u.vy * dt; u.vy = Math.max(0.25, u.vy - dt * 6.5);
      const k = u.t < 0.09 ? 0.6 + (u.t / 0.09) * (0.7 + u.pop) : 1 + Math.max(0, 0.3 + u.pop - (u.t - 0.09) * 5), f = Math.min(1, (u.life - u.t) / 0.25);
      let ox = -u.w / 2;
      for (let j = 0; j < u.cells.length && n < this.cap; j++) {
        const q = n++ * 4, w = u.ws[j]!, word = u.cells[j]! >= 16;
        A[q] = u.x; A[q + 1] = u.y; A[q + 2] = u.z; A[q + 3] = u.size * k; B[q] = ox + w / 2; B[q + 1] = word ? 3.55 : 0.94; B[q + 2] = u.cells[j]!; B[q + 3] = f; C[q] = u.r; C[q + 1] = u.g; C[q + 2] = u.b;
        ox += w;
      }
    }
    this.g.instanceCount = n; this.mesh.visible = n > 0;
    if (n) for (const t of [this.A, this.B, this.C]) { t.clearUpdateRanges(); t.addUpdateRange(0, n * 4); t.needsUpdate = true; }
  }
  clear() { this.list.length = 0; }
}
