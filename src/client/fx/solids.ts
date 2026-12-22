/** เอฟเฟกต์มีรูปทรง: รอยคมตามใบอาวุธ เสี้ยวคมยักษ์ กระสุน เสาแสง ม่านหนังใหญ่ กำแพงเงา */
import * as THREE from 'three';
import { ENV_GLSL, env } from '../gfx/env.ts';
import { toonShared } from '../gfx/toon.ts';

const NOISE = /* glsl */ `float h( vec2 p ) { p = fract( p * vec2( 123.34, 345.45 ) ); p += dot( p, p + 34.345 ); return fract( p.x * p.y ); }
float n( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f ); return mix( mix( h( i ), h( i + vec2( 1, 0 ) ), f.x ), mix( h( i + vec2( 0, 1 ) ), h( i + vec2( 1, 1 ) ), f.x ), f.y ); }`;
const PREM = { transparent: true, depthWrite: false, toneMapped: false, fog: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor } as const;

// ---------------------------------------------------------------- รอยคมตามใบอาวุธ
const ROWS = 14, SUB = 3, VN = (ROWS - 1) * SUB + 1;
export class Ribbon {
  readonly mesh: THREE.Mesh;
  private g = new THREE.BufferGeometry();
  private pos = new Float32Array(VN * 6); private uv = new Float32Array(VN * 4);
  private s: { b: THREE.Vector3; t: THREE.Vector3; a: number }[] = [];
  private free: { b: THREE.Vector3; t: THREE.Vector3; a: number }[] = [];
  private u: Record<string, THREE.IUniform>;
  on = false; dur = 0.17;
  constructor(color: THREE.Color) {
    const idx: number[] = []; for (let i = 0; i < VN - 1; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    this.g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage)); this.g.setAttribute('uv', new THREE.BufferAttribute(this.uv, 2).setUsage(THREE.DynamicDrawUsage)); this.g.setIndex(idx);
    this.u = { uC: { value: color }, uTheatre: toonShared.uTheatre, uPow: { value: 1 } };
    const m = new THREE.ShaderMaterial({ ...PREM, uniforms: this.u, vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * viewMatrix * vec4( position, 1.0 ); }',
      fragmentShader: `varying vec2 vUv; uniform vec3 uC; uniform float uTheatre; uniform float uPow; ${NOISE}
void main() { float a = vUv.x, y = vUv.y; float cut = n( vec2( a * 5.0, y * 13.0 ) ) * 0.7 + 0.3 * n( vec2( a * 9.0, y * 31.0 ) ); float k = smoothstep( 0.0, 0.30, y ) * step( a * 0.95 + ( 1.0 - y ) * 0.25, cut + 0.24 ) * ( 1.0 - a * a ); if ( k < 0.01 ) discard;
  float hot = smoothstep( 0.62, 0.95, y ) * ( 1.0 - a ); vec3 c = mix( uC * 0.85, vec3( 1.45 ), hot ) * uPow; c = mix( c, vec3( 0.02, 0.01, 0.01 ), uTheatre ); gl_FragColor = vec4( c * k, k * 0.28 ); }` });
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 7; this.mesh.visible = false;
  }
  set power(v: number) { this.u.uPow!.value = v; }
  push(b: THREE.Vector3, t: THREE.Vector3) {
    const q = this.free.pop() ?? { b: new THREE.Vector3(), t: new THREE.Vector3(), a: 0 };
    q.b.copy(b); q.t.copy(t); q.a = 0; this.s.unshift(q);
    if (this.s.length > ROWS) this.free.push(this.s.pop()!);
  }
  update(dt: number) {
    const S = this.s;
    for (const q of S) q.a += dt / this.dur;
    while (S.length && S[S.length - 1]!.a >= 1) this.free.push(S.pop()!);
    if (S.length < 2) { this.mesh.visible = false; return; }
    this.mesh.visible = true;
    let v = 0;
    const cr = (a: number, b: number, c: number, d: number, t: number) => 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
    for (let i = 0; i < S.length - 1; i++) {
      const p0 = S[Math.max(0, i - 1)]!, p1 = S[i]!, p2 = S[i + 1]!, p3 = S[Math.min(S.length - 1, i + 2)]!;
      for (let k = 0; k < SUB + (i === S.length - 2 ? 1 : 0); k++) {
        const t = k / SUB, o = v * 6, a = p1.a + (p2.a - p1.a) * t;
        for (let c = 0; c < 3; c++) { this.pos[o + c] = cr(p0.b.getComponent(c), p1.b.getComponent(c), p2.b.getComponent(c), p3.b.getComponent(c), t); this.pos[o + 3 + c] = cr(p0.t.getComponent(c), p1.t.getComponent(c), p2.t.getComponent(c), p3.t.getComponent(c), t); }
        this.uv[v * 4] = this.uv[v * 4 + 2] = a; this.uv[v * 4 + 1] = 0; this.uv[v * 4 + 3] = 1; v++;
      }
    }
    this.g.setDrawRange(0, Math.max(0, (v - 1) * 6)); this.g.getAttribute('position').needsUpdate = true; this.g.getAttribute('uv').needsUpdate = true;
  }
  clear() { while (this.s.length) this.free.push(this.s.pop()!); this.mesh.visible = false; }
  dispose() { this.g.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.removeFromParent(); }
}

// ---------------------------------------------------------------- เสี้ยวคม
export interface Arc { x: number; y: number; z: number; yaw: number; /** เอียงรอบแกนหน้า */ roll: number; /** เงยขึ้น */ pitch: number; r: number; /** กว้างใบ */ w: number; /** มุมกวาด เรเดียน */ a: number; t: number; life: number; dir: 1 | -1; color: THREE.Color; vx: number; vz: number; grow: number; hold: boolean; pow: number }
const ASEG = 28;
export class Arcs {
  readonly mesh: THREE.Mesh; private list: Arc[] = []; private g = new THREE.InstancedBufferGeometry(); private at: THREE.InstancedBufferAttribute[];
  constructor(private cap = 48) {
    const p: number[] = [], ix: number[] = [];
    for (let i = 0; i <= ASEG; i++) { p.push(i / ASEG, 0, 0, i / ASEG, 1, 0); if (i < ASEG) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); }
    this.g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); this.g.setIndex(ix); this.g.instanceCount = 0;
    this.at = ['iA', 'iB', 'iC', 'iD'].map((k) => { const t = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); t.setUsage(THREE.DynamicDrawUsage); this.g.setAttribute(k, t); return t; });
    const m = new THREE.ShaderMaterial({ ...PREM, uniforms: { uTheatre: toonShared.uTheatre },
      // iA = x y z yaw  iB = roll pitch r w  iC = สี + มุม  iD = เวลา 0..1, ทิศ, ค้าง, แรง
      vertexShader: /* glsl */ `attribute vec4 iA; attribute vec4 iB; attribute vec4 iC; attribute vec4 iD; varying vec2 vUv; varying vec4 vC; varying vec4 vD;
void main() { vUv = position.xy; vC = iC; vD = iD; float an = ( position.x - 0.5 ) * iC.w, th = sin( position.x * 3.14159 ); float rr = iB.z - iB.w * th * ( 1.0 - position.y );
  vec3 p = vec3( sin( an ) * rr, 0.0, cos( an ) * rr ); float c = cos( iB.x ), s = sin( iB.x ); p = vec3( p.x * c, p.x * s, p.z ); c = cos( iB.y ); s = sin( iB.y ); p = vec3( p.x, p.y * c + p.z * s, p.z * c - p.y * s ); c = cos( iA.w ); s = sin( iA.w ); p = vec3( p.x * c + p.z * s, p.y, p.z * c - p.x * s );
  gl_Position = projectionMatrix * viewMatrix * vec4( p + iA.xyz, 1.0 ); }`,
      fragmentShader: `varying vec2 vUv; varying vec4 vC; varying vec4 vD; uniform float uTheatre; ${NOISE}
void main() { float t = vD.x, u = vD.y > 0.0 ? vUv.x : 1.0 - vUv.x, k;
  if ( vD.z > 0.5 ) k = 1.0 - smoothstep( 0.7, 1.0, t ); else { float hd = smoothstep( 0.0, 0.42, t ) * 1.25, tl = smoothstep( 0.30, 1.0, t ) * 1.25; k = smoothstep( hd, hd - 0.06, u ) * smoothstep( tl - 0.25, tl + 0.05, u ); }
  float cut = n( vec2( u * 7.0, vUv.y * 9.0 ) ); k *= step( t * 0.75 - vUv.y * 0.35, cut ) * smoothstep( 0.0, 0.10, vUv.x ) * smoothstep( 1.0, 0.90, vUv.x ) * smoothstep( 0.0, 0.25, vUv.y ); if ( k < 0.01 ) discard;
  float hot = smoothstep( 0.60, 0.92, vUv.y ); vec3 c = mix( vC.rgb * 0.8, vec3( 1.5 ), hot ) * vD.w; c = mix( c, vec3( 0.02, 0.01, 0.01 ), uTheatre ); gl_FragColor = vec4( c * k, k * 0.25 ); }` });
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 7;
  }
  add(o: Partial<Arc> & { x: number; y: number; z: number; yaw: number; r: number; color: THREE.Color }): Arc {
    const a: Arc = { roll: 0, pitch: 0, w: o.r * 0.34, a: 2.6, t: 0, life: 0.26, dir: 1, vx: 0, vz: 0, grow: 0, hold: false, pow: 1, ...o };
    if (this.list.length >= this.cap) this.list.shift();
    this.list.push(a); return a;
  }
  update(dt: number) {
    const [A, B, C, D] = this.at.map((t) => t.array as Float32Array) as [Float32Array, Float32Array, Float32Array, Float32Array];
    let n = 0;
    for (let i = 0; i < this.list.length; i++) {
      const u = this.list[i]!; u.t += dt / u.life; if (u.t >= 1) { this.list.splice(i--, 1); continue; }
      u.x += u.vx * dt; u.z += u.vz * dt; u.r += u.grow * dt;
      const q = n++ * 4;
      A[q] = u.x; A[q + 1] = u.y; A[q + 2] = u.z; A[q + 3] = u.yaw; B[q] = u.roll; B[q + 1] = u.pitch; B[q + 2] = u.r; B[q + 3] = u.w; C[q] = u.color.r; C[q + 1] = u.color.g; C[q + 2] = u.color.b; C[q + 3] = u.a; D[q] = u.t; D[q + 1] = u.dir; D[q + 2] = u.hold ? 1 : 0; D[q + 3] = u.pow;
    }
    this.g.instanceCount = n; this.mesh.visible = n > 0;
    if (n) for (const t of this.at) { t.clearUpdateRanges(); t.addUpdateRange(0, n * 4); t.needsUpdate = true; }
  }
  clear() { this.list.length = 0; }
}

// ---------------------------------------------------------------- กระสุนและเสาแสง
export const SK = { blade: 0, arrow: 1, orb: 2, blob: 3, beam: 4, feather: 5, bolt: 6 } as const;
export interface Shot { k: number; x: number; y: number; z: number; dx: number; dy: number; dz: number; speed: number; dist: number; max: number; w: number; len: number; color: THREE.Color; a: number; spin: number; life: number; on: boolean; trail?: number; move?: (s: Shot, dt: number) => void; end?: (s: Shot) => void }
export class Shots {
  readonly mesh: THREE.Mesh; readonly list: Shot[] = []; private g = new THREE.InstancedBufferGeometry(); private at: THREE.InstancedBufferAttribute[];
  constructor(private cap = 90) {
    this.g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); this.g.setIndex([0, 1, 2, 0, 2, 3]); this.g.instanceCount = 0;
    this.at = ['iA', 'iB', 'iC', 'iD'].map((k) => { const t = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); t.setUsage(THREE.DynamicDrawUsage); this.g.setAttribute(k, t); return t; });
    const m = new THREE.ShaderMaterial({ ...PREM, uniforms: { uTime: env.uTime, uTheatre: env.uTheatre },
      // iA = ตำแหน่ง + ชนิด   iB = ทิศ + ครึ่งยาว   iC = สี + จาง   iD = ครึ่งกว้าง, หมุน
      vertexShader: /* glsl */ `attribute vec4 iA; attribute vec4 iB; attribute vec4 iC; attribute vec4 iD; varying vec2 vP; varying vec4 vC; varying float vK; varying float vS;
void main() { vP = position.xy; vC = iC; vK = iA.w; vS = fract( iD.y ); vec3 d = iB.xyz; vec3 p = iA.xyz;
  if ( vK == 2.0 || vK == 3.0 ) { vec4 mv = viewMatrix * vec4( p, 1.0 ); mv.xy += position.xy * iD.x; gl_Position = projectionMatrix * mv; }
  else { vec3 s = normalize( cross( d, cameraPosition - p ) ); gl_Position = projectionMatrix * viewMatrix * vec4( p + d * position.y * iB.w + s * position.x * iD.x, 1.0 ); } }`,
      fragmentShader: `varying vec2 vP; varying vec4 vC; varying float vK; varying float vS; uniform float uTime; uniform float uTheatre; ${NOISE}
void main() { float K = floor( vK + 0.5 ); float a = 0.0, o = 0.2; vec3 c = vC.rgb; vec2 p = vP;
  if ( K == 0.0 ) { float w = p.y > 0.35 ? ( 1.0 - p.y ) / 0.65 : ( 1.0 + p.y ) / 1.35 * 0.55; float d = abs( p.x ) / max( 0.01, w ); a = smoothstep( 1.0, 0.8, d ); c = mix( vC.rgb, vec3( 1.5 ), smoothstep( 0.7, 0.2, d ) * smoothstep( -0.6, 0.5, p.y ) ); a *= smoothstep( -1.0, 0.1, p.y ); }
  else if ( K == 1.0 ) { float hd = step( 0.72, p.y ) * smoothstep( 1.0, 0.8, abs( p.x ) / max( 0.01, ( 1.0 - p.y ) / 0.28 ) ); float sh = smoothstep( 0.20, 0.10, abs( p.x ) ) * smoothstep( -1.0, 0.7, p.y ) * step( p.y, 0.8 ); a = max( hd, sh ); c = mix( vC.rgb, vec3( 1.6 ), max( hd * 0.8, smoothstep( 0.4, 0.8, p.y ) ) ); }
  else if ( K == 2.0 ) { float r = length( p ), an = atan( p.y, p.x ); float f = n( vec2( an * 1.5 + uTime * 5.0, r * 5.0 - uTime * 4.0 + vS * 9.0 ) ); a = smoothstep( 0.62, 0.55, r ) + pow( max( 0.0, 1.0 - r ), 2.0 ) * 0.7; c = mix( vC.rgb, vec3( 1.5 ), smoothstep( 0.42, 0.18, r + ( f - 0.5 ) * 0.25 ) ); c = mix( c, vC.rgb * 0.18, step( 0.58, f ) * step( r, 0.58 ) * step( 0.30, r ) ); o = 0.6 * step( r, 0.6 ); }
  else if ( K == 3.0 ) { float r = length( p ), an = atan( p.y, p.x ); float e = 0.72 + 0.16 * n( vec2( an * 1.4 + uTime * 3.0, vS * 9.0 ) ); a = smoothstep( e, e - 0.06, r ); c = vC.rgb * mix( 0.35, 1.0, step( 0.0, dot( p, vec2( -0.45, 0.7 ) ) + 0.12 ) ); c = mix( c, vec3( 1.3 ), step( length( p - vec2( -0.25, 0.3 ) ), 0.12 ) ); o = 1.0; }
  else if ( K == 4.0 ) { float w = 1.0 - abs( p.x ); float y = p.y * 0.5 + 0.5; a = ( pow( w, 3.0 ) + 0.5 * smoothstep( 0.72, 0.9, w ) ) * pow( 1.0 - y, 1.4 ); c = mix( vC.rgb, vec3( 1.4 ), smoothstep( 0.7, 1.0, w ) * ( 1.0 - y ) ); o = 0.0; }
  else if ( K == 5.0 ) { float w = ( 1.0 - p.y * p.y ) * ( 0.7 + 0.3 * step( 0.1, fract( p.y * 5.0 + abs( p.x ) ) ) ); a = smoothstep( 1.0, 0.85, abs( p.x ) / max( 0.02, w ) ); c = mix( vC.rgb * 0.5, vC.rgb * 1.2, step( 0.0, p.x ) ); c = mix( c, vec3( 1.4 ), smoothstep( 0.12, 0.05, abs( p.x ) ) ); o = 0.9; }
  else { float j = ( n( vec2( p.y * 4.0 + floor( uTime * 24.0 ) * 3.7, vS * 9.0 ) ) - 0.5 ) * 1.3; float w = abs( p.x - j * ( 1.0 - p.y * p.y ) ); a = smoothstep( 0.30, 0.05, w ) + 0.4 * smoothstep( 0.9, 0.0, w ); c = mix( vC.rgb, vec3( 1.7 ), smoothstep( 0.16, 0.03, w ) ); o = 0.0; }
  a *= vC.a; if ( a < 0.004 ) discard; c = mix( c, vec3( 0.02, 0.01, 0.01 ), uTheatre ); gl_FragColor = vec4( c * a, a * mix( o, 1.0, uTheatre ) ); }` });
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 7;
  }
  add(o: Partial<Shot> & { k: number; x: number; y: number; z: number; color: THREE.Color }): Shot {
    const s: Shot = { dx: 0, dy: 0, dz: 1, speed: 0, dist: 0, max: 0, w: 0.2, len: 0.6, a: 1, spin: Math.random(), life: 9, on: true, ...o };
    if (this.list.length >= this.cap) { const d = this.list.shift()!; d.on = false; }
    this.list.push(s); return s;
  }
  update(dt: number, onTrail?: (s: Shot) => void) {
    const [A, B, C, D] = this.at.map((t) => t.array as Float32Array) as [Float32Array, Float32Array, Float32Array, Float32Array];
    let n = 0;
    for (let i = 0; i < this.list.length; i++) {
      const u = this.list[i]!;
      u.life -= dt; if (u.move) u.move(u, dt); else if (u.speed) { const d = u.speed * dt; u.x += u.dx * d; u.y += u.dy * d; u.z += u.dz * d; u.dist += d; if (u.max && u.dist >= u.max) u.on = false; }
      if (u.life <= 0) u.on = false;
      if (!u.on) { this.list.splice(i--, 1); u.end?.(u); continue; }
      if (u.trail && onTrail) onTrail(u);
      const q = n++ * 4;
      A[q] = u.x; A[q + 1] = u.y; A[q + 2] = u.z; A[q + 3] = u.k; B[q] = u.dx; B[q + 1] = u.dy; B[q + 2] = u.dz; B[q + 3] = u.len; C[q] = u.color.r; C[q + 1] = u.color.g; C[q + 2] = u.color.b; C[q + 3] = u.a; D[q] = u.w; D[q + 1] = u.spin;
    }
    this.g.instanceCount = n; this.mesh.visible = n > 0;
    if (n) for (const t of this.at) { t.clearUpdateRanges(); t.addUpdateRange(0, n * 4); t.needsUpdate = true; }
  }
  clear() { this.list.length = 0; }
}

// ---------------------------------------------------------------- ม่านหนังใหญ่ (โดเมน)
export class Dome {
  readonly mesh: THREE.Mesh; private u: Record<string, THREE.IUniform>; private t = 0; private dur = 1;
  constructor(x: number, z: number, r: number, sec: number, color: THREE.Color) {
    this.dur = sec; this.u = { ...env, uK: { value: 0 }, uC: { value: color.clone() }, uPierce: toonShared.uPierce, uR: { value: r } };
    const g = new THREE.CylinderGeometry(r, r, 9, 72, 1, true); g.translate(0, 4.5, 0);
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false, uniforms: this.u,
      vertexShader: 'varying vec2 vUv; varying vec3 vW; varying float vZ; void main() { vUv = uv; vec4 w = modelMatrix * vec4( position, 1.0 ); vW = w.xyz; vec4 mv = viewMatrix * w; vZ = -mv.z; gl_Position = projectionMatrix * mv; }',
      fragmentShader: /* glsl */ `varying vec2 vUv; varying vec3 vW; varying float vZ; uniform float uK; uniform vec3 uC; uniform sampler2D uPierce; uniform float uR;
${ENV_GLSL}
void main() { float y = vUv.y; if ( y > uK ) discard; float s = vUv.x * 6.28318 * uR;
  float fold = sin( vUv.x * 190.0 + sin( y * 5.0 + uTime * 1.3 ) ) * 0.5 + 0.5; vec3 c = mix( vec3( 0.36, 0.07, 0.02 ), vec3( 1.6, 0.8, 0.26 ), smoothstep( 0.75, 0.0, y ) ) * ( 0.8 + 0.2 * fold );
  vec2 q = vec2( s + uTime * 0.7, vW.y ) / 5.2; float cell = floor( q.x ); vec2 f = vec2( fract( q.x ), q.y * 1.05 ); float pz = texture2D( uPierce, f * 1.6 + cell * 0.37 ).r;
  float b = length( ( f - vec2( 0.5, 0.36 ) ) / vec2( 0.20, 0.34 ) ), hd = length( ( f - vec2( 0.53, 0.80 ) ) / vec2( 0.12, 0.13 ) ), cr = length( ( f - vec2( 0.53, 0.99 ) ) / vec2( 0.05, 0.16 ) ), ar = length( ( f - vec2( 0.76, 0.60 ) ) / vec2( 0.22, 0.045 ) ); float fig = smoothstep( 1.0, 0.94, min( min( b, hd ), min( cr, ar ) ) );
  c = mix( c, mix( vec3( 0.03, 0.006, 0.01 ), c * 0.9, smoothstep( 0.4, 0.6, pz ) * 0.7 ), fig ); c += uC * 0.35 * smoothstep( 0.35, 0.0, y ); c += vec3( 1.8, 1.0, 0.35 ) * smoothstep( 0.02, 0.0, abs( y - uK ) );
  float a = ( 0.62 - 0.40 * y ) * smoothstep( 1.0, 0.55, y ) + fig * 0.35 * smoothstep( 1.0, 0.7, y ); a *= gl_FrontFacing ? 0.35 : 1.0; a = max( a, smoothstep( 0.02, 0.0, abs( y - uK ) ) * 0.8 );
  gl_FragColor = vec4( finish( c, vZ * 0.4 ), a ); }` });
    this.mesh = new THREE.Mesh(g, m); this.mesh.position.set(x, 0, z); this.mesh.frustumCulled = false; this.mesh.renderOrder = 5;
  }
  /** คืน false เมื่อจบ */
  update(dt: number): boolean {
    this.t += dt; const k = Math.min(1, this.t / 0.7), o = Math.max(0, (this.t - this.dur) / 0.6);
    this.u.uK!.value = (1 - (1 - k) ** 3) * (1 - o) ** 2;
    return this.t < this.dur + 0.6;
  }
  dispose() { this.mesh.geometry.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.removeFromParent(); }
}

/** กำแพงเงายักษ์ของดั้งเหล็ก: แผ่นฉลุเรืองแสงเลื่อนไปข้างหน้า */
export class ShadowWall {
  readonly mesh: THREE.Mesh; private u: Record<string, THREE.IUniform>; private t = 0;
  constructor(x: number, z: number, yaw: number, w: number, private dist: number, private sec: number, color: THREE.Color, h = 5) {
    this.u = { ...env, uC: { value: color.clone() }, uK: { value: 0 }, uPierce: toonShared.uPierce, uW: { value: w / h } };
    const g = new THREE.PlaneGeometry(w, h, 12, 1); g.translate(0, h / 2, 0); const p = g.getAttribute('position'); for (let i = 0; i < p.count; i++) p.setZ(i, -((p.getX(i) / w) ** 2) * 2.4);
    const m = new THREE.ShaderMaterial({ ...PREM, uniforms: this.u, vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }',
      fragmentShader: /* glsl */ `varying vec2 vUv; uniform vec3 uC; uniform float uK; uniform sampler2D uPierce; uniform float uW; uniform float uTheatre; uniform float uTime;
void main() { vec2 q = vec2( ( vUv.x - 0.5 ) * uW, vUv.y ); float top = 0.80 + 0.16 * cos( q.x * 3.6 ) ; float in1 = step( vUv.y, top ); float e = smoothstep( 0.05, 0.0, top - vUv.y ) + smoothstep( 0.02, 0.0, min( vUv.x, 1.0 - vUv.x ) ); float hl = smoothstep( 0.4, 0.6, texture2D( uPierce, q * 0.9 ).r ); float bd = step( 0.47, abs( fract( q.x * 1.25 ) - 0.5 ) );
  vec3 c = mix( vec3( 0.03, 0.02, 0.03 ), uC * 1.1, max( hl * 0.85, bd * 0.7 ) ) + uC * 1.6 * e; float a = in1 * uK * smoothstep( 0.0, 0.06, vUv.y ); gl_FragColor = vec4( mix( c, vec3( 0.02 ), uTheatre ) * a, a * 0.72 ); }` });
    this.mesh = new THREE.Mesh(g, m); this.mesh.position.set(x, 0, z); this.mesh.rotation.y = yaw; this.mesh.frustumCulled = false; this.mesh.renderOrder = 5; this.x = x; this.z = z; this.yaw = yaw;
  }
  private x: number; private z: number; private yaw: number;
  update(dt: number): boolean {
    this.t += dt; const k = Math.min(1, this.t / this.sec), e = 1 - (1 - k) ** 2.4;
    this.mesh.position.set(this.x + Math.sin(this.yaw) * this.dist * e, 0, this.z + Math.cos(this.yaw) * this.dist * e);
    this.u.uK!.value = Math.min(1, this.t * 9) * (1 - Math.max(0, (this.t - this.sec) / 0.5));
    return this.t < this.sec + 0.5;
  }
  dispose() { this.mesh.geometry.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.removeFromParent(); }
}
