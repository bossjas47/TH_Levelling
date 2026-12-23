/** เม็ดเอฟเฟกต์ทั้งหมดในคำสั่งวาดเดียว: ประกายไฟ หมึกกระเซ็น ควันตัดชั้น ดาววาบ เส้นคม */
import * as THREE from 'three';
import { toonShared } from '../gfx/toon.ts';

/** ชนิดเม็ด */
export const P = { dot: 0, spark: 1, ink: 2, star: 3, slash: 4, scrap: 5, ring: 6, smoke: 7, ember: 8, bolt: 9 } as const;
export interface PartOpt { x: number; y: number; z: number; vx?: number; vy?: number; vz?: number; life: number; size: number; grow?: number; color: THREE.Color; a?: number; k: number; grav?: number; drag?: number; rot?: number; spin?: number; /** 0 = เรืองแสงบวก 1 = ทึบ */ solid?: number; len?: number }

export class Particles {
  readonly mesh: THREE.Mesh;
  private g = new THREE.InstancedBufferGeometry();
  private A: Float32Array; private B: Float32Array; private C: Float32Array;
  private aA: THREE.InstancedBufferAttribute; private aB: THREE.InstancedBufferAttribute; private aC: THREE.InstancedBufferAttribute;
  private s: Float32Array; private n = 0;
  /** ตัวคูณจำนวนตามคุณภาพ */ rate = 1;
  constructor(readonly cap = 900) {
    this.A = new Float32Array(cap * 4); this.B = new Float32Array(cap * 4); this.C = new Float32Array(cap * 4); this.s = new Float32Array(cap * F);
    const at = (d: Float32Array) => { const t = new THREE.InstancedBufferAttribute(d, 4); t.setUsage(THREE.DynamicDrawUsage); return t; };
    this.aA = at(this.A); this.aB = at(this.B); this.aC = at(this.C);
    this.g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); this.g.setIndex([0, 1, 2, 0, 2, 3]);
    this.g.setAttribute('iA', this.aA); this.g.setAttribute('iB', this.aB); this.g.setAttribute('iC', this.aC); this.g.instanceCount = 0;
    const m = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false, fog: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { uTheatre: toonShared.uTheatre },
      // iA = ตำแหน่ง+ขนาด  iB = ความเร็ว(ใช้ยืดประกาย) หรือมุม  iC = สี+ชนิด.ความจาง
      vertexShader: /* glsl */ `attribute vec4 iA; attribute vec4 iB; attribute vec4 iC; varying vec2 vP; varying vec3 vC; varying float vK; varying float vA; varying float vS;
void main() { vP = position.xy; vC = iC.rgb; vK = floor( iC.w ); vA = fract( iC.w ) * 1.0101; vS = fract( iA.x * 3.17 + iB.w );
  vec4 mv = viewMatrix * vec4( iA.xyz, 1.0 ); vec2 q = position.xy;
  if ( vK == 1.0 || vK == 9.0 ) { vec3 d = ( viewMatrix * vec4( iB.xyz, 0.0 ) ).xyz; float L = max( length( d ), 0.001 ); vec2 u = d.xy / max( length( d.xy ), 0.001 ); mv.xyz += d * ( q.y * 0.5 ); mv.xy += vec2( -u.y, u.x ) * q.x * iA.w; }
  else if ( vK == 4.0 ) { float c = cos( iB.x ), s = sin( iB.x ); vec2 e = vec2( q.x * iB.y, q.y * iA.w ); mv.xy += vec2( e.x * c - e.y * s, e.x * s + e.y * c ); mv.z += 0.3; }
  else { float c = cos( iB.x ), s = sin( iB.x ); mv.xy += vec2( q.x * c - q.y * s, q.x * s + q.y * c ) * iA.w; }
  gl_Position = projectionMatrix * mv; }`,
      fragmentShader: /* glsl */ `varying vec2 vP; varying vec3 vC; varying float vK; varying float vA; varying float vS; uniform float uTheatre;
float h( vec2 p ) { p = fract( p * vec2( 123.34, 345.45 ) ); p += dot( p, p + 34.345 ); return fract( p.x * p.y ); }
float n( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f ); return mix( mix( h( i ), h( i + vec2( 1, 0 ) ), f.x ), mix( h( i + vec2( 0, 1 ) ), h( i + vec2( 1, 1 ) ), f.x ), f.y ); }
void main() { float K = floor( vK + 0.5 ); float r = length( vP ), a = 0.0, o = 0.0; vec3 c = vC;
  if ( K == 0.0 ) { a = pow( max( 0.0, 1.0 - r ), 2.2 ) * vA; }
  else if ( K == 1.0 ) { float w = 1.0 - abs( vP.x ), l = 1.0 - abs( vP.y ); a = smoothstep( 0.0, 0.5, w * smoothstep( 0.0, 0.8, l ) ) * vA; c = mix( vC, vec3( 1.3 ), smoothstep( 0.5, 1.0, w ) * vA ); }
  else if ( K == 2.0 ) { float e = 0.62 + 0.34 * n( vec2( atan( vP.y, vP.x ) * 1.6 + vS * 20.0, vS * 9.0 ) ); a = smoothstep( e, e - 0.05, r ) * step( 1.0 - vA, 0.15 + n( vP * 3.0 + vS * 30.0 ) ); o = 1.0; }
  else if ( K == 3.0 ) { vec2 q = abs( vP ); float s = max( 0.0, 1.0 - q.x * 7.0 * ( 1.0 + q.y * 3.0 ) ) * ( 1.0 - q.y ) + max( 0.0, 1.0 - q.y * 7.0 * ( 1.0 + q.x * 3.0 ) ) * ( 1.0 - q.x ); a = ( s + 0.8 * pow( max( 0.0, 1.0 - r ), 3.0 ) ) * vA; c = mix( vC, vec3( 1.4 ), min( 1.0, s ) ); }
  else if ( K == 4.0 ) { float w = abs( vP.y ) / max( 0.02, 1.0 - vP.x * vP.x ); a = smoothstep( 1.0, 0.55, w ) * vA; c = mix( vC * 1.3, vec3( 1.6 ), smoothstep( 0.6, 0.2, w ) ); }
  else if ( K == 5.0 ) { a = step( abs( vP.x ), 0.55 + 0.3 * vP.y ) * step( abs( vP.y ), 0.8 ) * vA; o = 0.7; }
  else if ( K == 6.0 ) { a = smoothstep( 0.16, 0.02, abs( r - 0.82 ) ) * vA; }
  else if ( K == 7.0 ) { float e = 0.70 + 0.28 * n( vec2( atan( vP.y, vP.x ) * 1.3 + vS * 30.0, vS * 5.0 ) ); float m = smoothstep( e, e - 0.06, r ); c = vC * mix( 0.55, 1.0, step( 0.1, dot( vP, vec2( -0.5, 0.75 ) ) + 0.25 * n( vP * 4.0 + vS * 11.0 ) ) ); a = m * step( 1.0 - vA, 0.1 + n( vP * 2.6 + vS * 17.0 ) ); o = 1.0; }
  else if ( K == 8.0 ) { a = step( abs( vP.x ) + abs( vP.y ), 0.9 ) * vA; c = vC * 1.5; }
  else { float jit = ( n( vec2( vP.y * 5.0 + vS * 60.0, vS * 31.0 ) ) - 0.5 ) * 1.4 + ( n( vec2( vP.y * 13.0 + vS * 60.0, vS * 7.0 ) ) - 0.5 ) * 0.7; float w = abs( vP.x - jit * ( 1.0 - vP.y * vP.y ) ); a = ( smoothstep( 0.22, 0.03, w ) + 0.35 * smoothstep( 0.7, 0.0, w ) ) * vA; c = mix( vC, vec3( 1.6 ), smoothstep( 0.12, 0.02, w ) ); }
  if ( a < 0.004 ) discard; c = mix( c, vec3( 0.02, 0.01, 0.01 ), uTheatre ); o = mix( o, 1.0, uTheatre );
  gl_FragColor = vec4( c * a, a * o ); }`,
    });
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 8;
  }
  add(o: PartOpt) {
    if (this.n >= this.cap) return;
    const i = this.n++ * F, s = this.s;
    s[i] = o.x; s[i + 1] = o.y; s[i + 2] = o.z; s[i + 3] = o.vx ?? 0; s[i + 4] = o.vy ?? 0; s[i + 5] = o.vz ?? 0; s[i + 6] = o.life; s[i + 7] = o.life; s[i + 8] = o.size; s[i + 9] = o.grow ?? 0;
    s[i + 10] = o.color.r; s[i + 11] = o.color.g; s[i + 12] = o.color.b; s[i + 13] = o.a ?? 1; s[i + 14] = o.k; s[i + 15] = o.grav ?? 0; s[i + 16] = o.drag ?? 0; s[i + 17] = o.rot ?? 0; s[i + 18] = o.spin ?? 0; s[i + 19] = o.len ?? 0.05;
  }
  update(dt: number) {
    const s = this.s, A = this.A, B = this.B, C = this.C, rub = Math.exp(-55 * dt);
    for (let j = 0; j < this.n; j++) {
      let i = j * F;
      s[i + 6]! -= dt;
      if (s[i + 6]! <= 0) { const l = --this.n * F; if (l !== i) s.copyWithin(i, l, l + F); j--; continue; }
      i = j * F;
      const dr = Math.exp(-s[i + 16]! * dt);
      s[i + 3]! *= dr; s[i + 4] = s[i + 4]! * dr - s[i + 15]! * dt; s[i + 5]! *= dr;
      if (s[i + 14] !== 9) { s[i]! += s[i + 3]! * dt; s[i + 1]! += s[i + 4]! * dt; s[i + 2]! += s[i + 5]! * dt; }
      if (s[i + 1]! < 0.03 && s[i + 15]! > 0) { s[i + 1] = 0.03; s[i + 3]! *= rub; s[i + 5]! *= rub; s[i + 4] = Math.abs(s[i + 4]!) * 0.3; }
      s[i + 17]! += s[i + 18]! * dt;
      const t = 1 - s[i + 6]! / s[i + 7]!, k = s[i + 14]!, q = j * 4, sz = s[i + 8]! * (1 + s[i + 9]! * t);
      A[q] = s[i]!; A[q + 1] = s[i + 1]!; A[q + 2] = s[i + 2]!; A[q + 3] = k === 1 || k === 8 ? sz * (1 - t * 0.7) : sz;
      if (k === 1 || k === 9) { const L = s[i + 19]!; B[q] = s[i + 3]! * L; B[q + 1] = s[i + 4]! * L; B[q + 2] = s[i + 5]! * L; if (k === 9) { B[q] = s[i + 3]!; B[q + 1] = s[i + 4]!; B[q + 2] = s[i + 5]!; } } else { B[q] = s[i + 17]!; B[q + 1] = s[i + 19]! * (1 + t * 0.25); }
      B[q + 3] = s[i + 7]!;
      const fade = k === 2 || k === 7 ? 1 - t * t : k === 4 || k === 9 ? 1 - t * t * t : 1 - t;
      C[q] = s[i + 10]!; C[q + 1] = s[i + 11]!; C[q + 2] = s[i + 12]!; C[q + 3] = k + Math.min(0.99, Math.max(0, s[i + 13]! * fade) * 0.99);
    }
    this.g.instanceCount = this.n; this.mesh.visible = this.n > 0;
    if (this.n) for (const a of [this.aA, this.aB, this.aC]) { a.clearUpdateRanges(); a.addUpdateRange(0, this.n * 4); a.needsUpdate = true; }
  }
  clear() { this.n = 0; }
}
const F = 20;
