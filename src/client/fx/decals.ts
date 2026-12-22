/** ลายบนพื้น: เตือนท่าศัตรู คลื่นกระแทก วงอักขระ ทุ่งไฟ วงฟื้น วงเล็ง  ทุกลายวาดด้วยสูตรในคำสั่งเดียว */
import * as THREE from 'three';
import { env } from '../gfx/env.ts';

export const DK = { arc: 0, line: 1, circle: 2, shock: 3, glyph: 4, crack: 5, fire: 6, mend: 7, lock: 8, trap: 9, arrows: 10, aim: 11, seal: 12, path: 13 } as const;
export interface Decal {
  k: number; x: number; y: number; z: number; yaw: number;
  /** รัศมีหรือความยาว */ r: number; /** มุม (เรเดียน) หรือความกว้าง */ w: number;
  /** 0..1 ความคืบหน้า */ p: number; a: number; color: THREE.Color; seed: number;
  /** อายุคงเหลือ (วินาที) ถ้าไม่ใส่ = อยู่จนสั่งลบ */ life?: number; max?: number; grow?: number; auto?: 1; on: boolean;
}

export class Decals {
  readonly mesh: THREE.Mesh;
  readonly list: Decal[] = [];
  private g = new THREE.InstancedBufferGeometry();
  private at: THREE.InstancedBufferAttribute[];
  constructor(readonly cap = 110) {
    this.g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); this.g.setIndex([0, 2, 1, 0, 3, 2]);
    this.at = ['iA', 'iB', 'iC', 'iD'].map((n) => { const t = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); t.setUsage(THREE.DynamicDrawUsage); this.g.setAttribute(n, t); return t; });
    this.g.instanceCount = 0;
    const m = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false, fog: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -40,
      uniforms: { uTime: env.uTime, uTheatre: env.uTheatre },
      // iA = x y z yaw   iB = ชนิด r w p   iC = สี + จาง   iD = seed
      vertexShader: /* glsl */ `attribute vec4 iA; attribute vec4 iB; attribute vec4 iC; attribute vec4 iD; varying vec2 q; varying vec4 vB; varying vec4 vC; varying float vS;
void main() { vB = iB; vC = iC; vS = iD.x; float R = iB.y + 0.5; vec2 e = position.xz * R;
  if ( iB.x == 1.0 || iB.x == 13.0 ) e = vec2( position.x * ( iB.z * 0.5 + 0.4 ), ( position.z * 0.5 + 0.5 ) * ( iB.y + 0.8 ) - 0.4 );
  q = e; float c = cos( iA.w ), s = sin( iA.w ); vec3 p = vec3( iA.x + e.x * c + e.y * s, iA.y, iA.z - e.x * s + e.y * c ); gl_Position = projectionMatrix * viewMatrix * vec4( p, 1.0 ); }`,
      fragmentShader: /* glsl */ `varying vec2 q; varying vec4 vB; varying vec4 vC; varying float vS; uniform float uTime; uniform float uTheatre;
float h( vec2 p ) { p = fract( p * vec2( 123.34, 345.45 ) ); p += dot( p, p + 34.345 ); return fract( p.x * p.y ); }
float n( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f ); return mix( mix( h( i ), h( i + vec2( 1, 0 ) ), f.x ), mix( h( i + vec2( 0, 1 ) ), h( i + vec2( 1, 1 ) ), f.x ), f.y ); }
float ln( float d, float w ) { float e = fwidth( d ) + 0.004; return smoothstep( w + e, w - e * 0.2, abs( d ) ); }
/** เติมลายเตือน: d = ระยะเข้าไปในรูป (บวก = ข้างใน)  g = 0..1 ความคืบหน้าตามทิศโจมตี */
vec4 warn( float d, float g, float p ) {
  float e = fwidth( d ) + 0.005, in1 = smoothstep( -e, e, d ); if ( in1 < 0.01 ) return vec4( 0.0 );
  float hat = smoothstep( 0.42, 0.50, abs( fract( ( q.x + q.y ) * 1.15 - uTime * 0.35 ) - 0.5 ) * 2.0 * 0.5 + 0.18 );
  float fill = smoothstep( 0.0, 0.02, p - g ), front = smoothstep( 0.42, 0.0, abs( p - g ) * vB.y ) * step( 0.02, p );
  float edge = smoothstep( 0.17, 0.09, d ), glow = smoothstep( 0.75, 0.0, d );
  vec3 M = vC.rgb; vec3 c = M * ( 0.16 + 0.20 * hat + 0.26 * glow + fill * 0.36 ); c += ( M * 1.1 + 0.55 ) * edge + ( M * 0.9 + 0.32 ) * front; float hot = smoothstep( 0.86, 1.0, p ); c += ( M * 0.34 + 0.07 ) * hot;
  return vec4( c, 0.30 + 0.24 * fill + 0.3 * edge ) * in1; }
void main() {
  float K = floor( vB.x + 0.5 ), R = vB.y, W = vB.z, p = vB.w, r = length( q ), a = atan( q.x, q.y ), A = vC.a; vec3 C = vC.rgb; vec4 o = vec4( 0.0 );
  if ( K == 0.0 ) { float d = R - r; if ( W < 6.2 ) d = min( d, ( W * 0.5 - abs( a ) ) * r ); o = warn( d, r / R, p ); }
  else if ( K == 1.0 ) { float d = min( min( W * 0.5 - abs( q.x ), R - q.y ), q.y ); o = warn( d, q.y / R, p ); }
  else if ( K == 2.0 ) o = warn( R - r, r / R, p );
  else if ( K == 3.0 ) { float f = R * ( 0.15 + 0.85 * ( 1.0 - pow( 1.0 - p, 2.6 ) ) ), b = 1.0 - p; float w = 0.05 + 0.24 * b * R * 0.25; float s = smoothstep( w, 0.0, abs( r - f ) ) + 0.35 * smoothstep( w * 3.4, 0.0, f - r ) * step( r, f ); float ray = step( 0.55, n( vec2( a * 9.0 + vS * 20.0, vS * 7.0 ) ) ) * step( r, f ) * smoothstep( f * 0.5, f, r ); o = vec4( mix( C, vec3( 1.4 ), smoothstep( w * 0.5, 0.0, abs( r - f ) ) ) * ( s + ray * 0.35 ) * b, 0.0 ); }
  else if ( K == 4.0 ) { float t = uTime * 0.5, s = 0.0, x = r / R; float in1 = smoothstep( 1.0, 0.985, x ); s += ln( r - R * 0.97, 0.03 ) + ln( r - R * 0.90, 0.012 ) + ln( r - R * 0.62, 0.016 );
    float k = floor( ( a + t ) / 6.28318 * 24.0 ), f = fract( ( a + t ) / 6.28318 * 24.0 ) - 0.5; vec2 g = vec2( f * 6.28318 / 24.0 * r, r - R * 0.80 ) / ( R * 0.07 ); float gl = step( 0.5, h( vec2( k, 1.0 + floor( g.y * 2.0 + 2.0 ) ) ) ) * step( abs( g.x ), 0.75 ) * step( abs( g.y ), 1.0 ) + step( abs( g.x - 0.1 ), 0.16 ) * step( abs( g.y ), 1.1 ); s += min( 1.0, gl ) * 0.8;
    float sq = 0.0; for ( int i = 0; i < 2; i ++ ) { float c = cos( -t * 0.8 + float( i ) * 0.7854 ), z = sin( -t * 0.8 + float( i ) * 0.7854 ); vec2 u = abs( vec2( q.x * c - q.y * z, q.x * z + q.y * c ) ); sq += ln( max( u.x, u.y ) - R * 0.42, 0.014 ); } s += sq;
    o = vec4( C * ( s * 1.15 + 0.10 * in1 + 0.22 * smoothstep( 0.7, 1.0, x ) * in1 ), 0.10 * in1 ); }
  else if ( K == 5.0 ) { float k = n( vec2( a * 3.0 + vS * 30.0, 1.0 ) ), l = R * ( 0.55 + 0.45 * k ); float cr = smoothstep( 0.05, 0.0, abs( fract( a * 1.75 + 0.12 * n( q * 2.0 + vS ) * 6.0 + vS ) - 0.5 ) * r * 0.55 - 0.02 * ( 1.0 - r / l ) ) * step( r, l ); float sc = smoothstep( 1.0, 0.2, r / ( R * 0.75 ) ) * 0.5; float ht = 1.0 - p; o = vec4( C * cr * ht * ht * 1.2, max( cr * 0.85, sc * ( 0.6 + 0.4 * n( q * 3.0 ) ) ) * min( 1.0, ht * 2.0 ) ); }
  else if ( K == 6.0 ) { float e = R * ( 0.88 + 0.12 * n( vec2( a * 3.0, uTime * 1.4 + vS * 9.0 ) ) ), in1 = smoothstep( e, e - 0.12, r ); float f = n( q * 1.5 + vec2( vS * 20.0, -uTime * 1.3 ) ) * 0.65 + n( q * 3.4 - vec2( 0.0, uTime * 2.2 ) ) * 0.35; vec3 c = mix( C * 0.07, C * 0.30, step( 0.47, f ) ); c = mix( c, C * 0.42 + vec3( 0.34, 0.24, 0.08 ), step( 0.63, f ) ); c += C * 0.7 * smoothstep( 0.22, 0.0, abs( r - e + 0.12 ) ); o = vec4( c, 0.5 ) * in1; }
  else if ( K == 7.0 ) { float x = r / R, in1 = smoothstep( 1.0, 0.99, x ); float pul = fract( uTime * 0.6 ); float s = ln( r - R * 0.97, 0.05 ) + ln( r - R * pul, 0.03 ) * ( 1.0 - pul ); float pe = abs( cos( a * 4.0 + uTime * 0.3 ) ) * 0.34 + 0.40; s += ln( r - R * pe, 0.025 ) * 0.9 + ln( r - R * ( pe * 0.55 ), 0.02 ) * 0.7; o = vec4( C * ( s + 0.13 * in1 ), 0.05 * in1 ); }
  else if ( K == 8.0 ) { float t = a + uTime * 1.6, s = ln( r - R, 0.035 ) * step( 0.25, fract( t / 6.28318 * 4.0 ) ); float d = ln( r - R * 0.84, 0.015 ); o = vec4( C * ( s * 1.3 + d * 0.5 ), 0.25 * s ); }
  else if ( K == 9.0 ) { float x = r / R; float s = ln( r - R * 0.96, 0.03 ) + ln( abs( sin( a * 4.0 + uTime ) ) * r - R * 0.30, 0.02 ) * step( r, R ) * step( R * 0.2, r ) + ln( r - R * 0.25, 0.03 ); o = vec4( C * ( s + 0.12 * step( x, 1.0 ) ), 0.18 * step( x, 1.0 ) ); }
  else if ( K == 10.0 ) { float x = r / R, in1 = step( x, 1.0 ); vec2 g = q * 1.4; vec2 id = floor( g ); float dl = fract( uTime * 2.6 + h( id + vS ) * 5.0 ); vec2 f = fract( g ) - 0.5; float s = ln( length( f ) - dl * 0.42, 0.05 ) * ( 1.0 - dl ); o = vec4( C * ( ln( r - R * 0.98, 0.04 ) + s * in1 * 0.9 + 0.10 * in1 ), 0.10 * in1 ); }
  else if ( K == 11.0 ) { float s = ln( r - R * 0.96, 0.03 ) + ln( r - R * ( 0.3 + 0.08 * sin( uTime * 5.0 ) ), 0.02 ); s += ln( min( abs( q.x ), abs( q.y ) ), 0.012 ) * step( R * 0.45, r ) * step( r, R * 0.75 ); o = vec4( C * ( s + 0.08 * step( r, R ) ), 0.0 ); }
  else if ( K == 12.0 ) { float x = r / R, in1 = step( x, 1.0 ); float ar = step( ( a + 3.14159 ) / 6.28318, p ); float s = ln( r - R * 0.93, 0.05 ) * 0.5 + smoothstep( 0.06, 0.0, abs( r - R * 0.80 ) - 0.05 ) * ar * 1.4; float k = abs( fract( a / 6.28318 * 8.0 + uTime * 0.12 ) - 0.5 ); s += ln( r - R * ( 0.30 + 0.35 * k ), 0.03 ) * 0.9; o = vec4( C * ( s + 0.16 * in1 ), 0.22 * in1 ); }
  else { float s = smoothstep( W * 0.5, W * 0.35, abs( q.x ) ) * step( 0.0, q.y ) * step( q.y, R ); float ch = step( 0.5, fract( ( q.y - abs( q.x ) * 0.8 ) * 0.9 - uTime * 1.6 ) ); o = vec4( C * s * ( 0.15 + 0.55 * ch ) * smoothstep( R, R * 0.6, q.y ), 0.0 ); }
  o *= A; if ( o.a + max( o.r, max( o.g, o.b ) ) < 0.004 ) discard; gl_FragColor = mix( o, vec4( vec3( 0.02, 0.01, 0.01 ) * o.a, o.a ), uTheatre ); }`,
    });
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 2;
  }
  add(o: Partial<Decal> & { k: number; x: number; z: number; r: number }): Decal {
    const d: Decal = { y: 0.05, yaw: 0, w: 0, p: 0, a: 1, color: new THREE.Color(1, 1, 1), seed: Math.random(), on: true, ...o };
    if (d.life) d.max = d.life;
    if (this.list.length >= this.cap) this.list.shift()!.on = false;
    this.list.push(d);
    return d;
  }
  remove(d: Decal | null | undefined) { if (d) d.on = false; }
  update(dt: number) {
    const [A, B, C, D] = this.at.map((t) => t.array as Float32Array) as [Float32Array, Float32Array, Float32Array, Float32Array];
    let n = 0;
    for (let i = 0; i < this.list.length; i++) {
      const d = this.list[i]!;
      if (d.life !== undefined) { d.life -= dt; if (d.life <= 0) d.on = false; if (d.auto) d.p = 1 - Math.max(0, d.life) / d.max!; }
      if (!d.on) { this.list.splice(i--, 1); continue; }
      if (d.grow) d.r += d.grow * dt;
      const q = n++ * 4;
      A[q] = d.x; A[q + 1] = d.y; A[q + 2] = d.z; A[q + 3] = d.yaw; B[q] = d.k; B[q + 1] = d.r; B[q + 2] = d.w; B[q + 3] = d.p; C[q] = d.color.r; C[q + 1] = d.color.g; C[q + 2] = d.color.b; C[q + 3] = d.a; D[q] = d.seed;
    }
    this.g.instanceCount = n; this.mesh.visible = n > 0;
    if (n) for (const t of this.at) { t.clearUpdateRanges(); t.addUpdateRange(0, n * 4); t.needsUpdate = true; }
  }
  clear() { for (const d of this.list) d.on = false; this.list.length = 0; }
}
