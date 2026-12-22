/** ภาพรวมทั้งจอ: เรืองแสง ปรับสี ขอบมืด เกรนฟิล์ม แรงกระแทก  เขียนเองเพื่อให้เบาบนมือถือ */
import * as THREE from 'three';
import type { Mood } from './mood.ts';
import { toonShared } from './toon.ts';

const VERT = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;
/** จุดภาพเสีย (NaN) เพียงจุดเดียวจะลามทั้งจอผ่านแสงฟุ้ง จึงคัดทิ้งตั้งแต่ต้นทาง */
const OK = /* glsl */ `vec3 ok( vec3 c ) { return c.r + c.g + c.b < 9e3 && c.r + c.g + c.b > -9e3 ? c : vec3( 0.0 ); }\n`;
const BRIGHT = /* glsl */ `${OK}varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float cut;
vec3 b( vec2 o ) { vec3 c = min( ok( texture2D( t, vUv + o * px ).rgb ), vec3( 6.0 ) ); float l = max( c.r, max( c.g, c.b ) ); return c * smoothstep( cut, cut + 0.55, l ); }
void main() { gl_FragColor = vec4( ( b( vec2( -1, -1 ) ) + b( vec2( 1, -1 ) ) + b( vec2( -1, 1 ) ) + b( vec2( 1, 1 ) ) ) * 0.25, 1.0 ); }`;
const DOWN = /* glsl */ `varying vec2 vUv; uniform sampler2D t; uniform vec2 px;
void main() { vec3 c = texture2D( t, vUv ).rgb * 4.0; c += texture2D( t, vUv + vec2( -1, -1 ) * px ).rgb + texture2D( t, vUv + vec2( 1, -1 ) * px ).rgb + texture2D( t, vUv + vec2( -1, 1 ) * px ).rgb + texture2D( t, vUv + vec2( 1, 1 ) * px ).rgb; gl_FragColor = vec4( c / 8.0, 1.0 ); }`;
const UP = /* glsl */ `varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float k;
void main() { vec3 c = ( texture2D( t, vUv + vec2( -1, 0 ) * px ).rgb + texture2D( t, vUv + vec2( 1, 0 ) * px ).rgb + texture2D( t, vUv + vec2( 0, -1 ) * px ).rgb + texture2D( t, vUv + vec2( 0, 1 ) * px ).rgb ) * 2.0;
  c += texture2D( t, vUv + vec2( -.7, -.7 ) * px ).rgb + texture2D( t, vUv + vec2( .7, -.7 ) * px ).rgb + texture2D( t, vUv + vec2( -.7, .7 ) * px ).rgb + texture2D( t, vUv + vec2( .7, .7 ) * px ).rgb; gl_FragColor = vec4( c / 12.0 * k, 1.0 ); }`;
const FINAL = /* glsl */ `${OK}varying vec2 vUv; uniform sampler2D t; uniform sampler2D bl; uniform float uBloom; uniform vec3 uLift; uniform vec3 uGain; uniform float uSat;
uniform float uTime; uniform float uHurt; uniform float uLow; uniform float uRush; uniform vec4 uFlash; uniform vec2 uRes; uniform float uVig; uniform float uWarp; uniform vec2 uWarpAt;
float hs( vec2 p ) { p = fract( p * vec2( 123.34, 345.45 ) ); p += dot( p, p + 34.345 ); return fract( p.x * p.y ); }
vec3 shoulder( vec3 x ) { return mix( x, 0.78 + 0.22 * ( 1.0 - exp( -max( x - 0.78, 0.0 ) / 0.30 ) ), step( 0.78, x ) ); }
void main() {
  vec2 q = vUv - 0.5; float d2 = dot( q, q );
  vec2 uv = vUv;
  if ( uWarp > 0.001 ) { vec2 w = vUv - uWarpAt; w.x *= uRes.x / uRes.y; float r = length( w ); float R = ( 1.0 - uWarp ) * 0.9; float k = smoothstep( 0.14, 0.0, abs( r - R ) ) * uWarp; uv += normalize( w + 1e-5 ) * k * 0.03; }
  vec3 c = ok( texture2D( t, uv ).rgb );
  if ( uRush > 0.001 ) { vec3 s = vec3( 0.0 ); for ( int i = 1; i <= 5; i++ ) s += texture2D( t, 0.5 + ( uv - 0.5 ) * ( 1.0 - float( i ) * 0.022 * uRush * smoothstep( 0.02, 0.3, d2 ) * 3.0 ) ).rgb; c = mix( c, s / 5.0, smoothstep( 0.02, 0.16, d2 ) * min( 1.0, uRush * 1.4 ) );
    float a = atan( q.y, q.x ); float ln = step( 0.80, hs( vec2( floor( a * 46.0 ), floor( uTime * 24.0 ) ) ) ) * smoothstep( 0.10, 0.30, d2 ); c += ln * 0.10 * uRush; }
  c += texture2D( bl, uv ).rgb * uBloom;
  c = shoulder( c * uGain + uLift * ( 1.0 - smoothstep( 0.0, 0.5, max( c.r, max( c.g, c.b ) ) ) ) );
  float l = dot( c, vec3( 0.25, 0.6, 0.15 ) );
  c = mix( vec3( l ), c, uSat * ( 1.0 - uLow * 0.55 ) );
  float vig = smoothstep( 0.16, 0.62, d2 );
  c *= 1.0 - vig * uVig;
  float beat = 0.6 + 0.4 * sin( uTime * 5.2 );
  c = mix( c, vec3( 0.42, 0.012, 0.03 ), clamp( smoothstep( 0.07, 0.42, d2 ) * uHurt * 0.8 + smoothstep( 0.14, 0.5, d2 ) * uLow * 0.55 * beat, 0.0, 0.9 ) );
  c = mix( c, uFlash.rgb, uFlash.a );
  c = pow( max( c, 0.0 ), vec3( 1.0 / 2.2 ) );
  c += ( hs( vUv * uRes + fract( uTime ) * 71.0 ) - 0.5 ) * 0.022;
  gl_FragColor = vec4( c, 1.0 );
}`;

export interface PostOpt { samples: number; levels: number; bloom: boolean }

export class Post {
  private rt: THREE.WebGLRenderTarget;
  private mips: THREE.WebGLRenderTarget[] = [];
  private quad: THREE.Mesh;
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private mB: THREE.ShaderMaterial; private mD: THREE.ShaderMaterial; private mU: THREE.ShaderMaterial; private mF: THREE.ShaderMaterial;
  readonly u: Record<string, THREE.IUniform>;
  private w = 4; private h = 4;

  constructor(readonly gl: THREE.WebGLRenderer, private opt: PostOpt) {
    const mk = (f: string, u: Record<string, THREE.IUniform>, add = false) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NoBlending, toneMapped: false });
    this.mB = mk(BRIGHT, { t: { value: null }, px: { value: new THREE.Vector2() }, cut: { value: 1.0 } });
    this.mD = mk(DOWN, { t: { value: null }, px: { value: new THREE.Vector2() } });
    this.mU = mk(UP, { t: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 1 } }, true);
    this.u = {
      t: { value: null }, bl: { value: null }, uBloom: { value: 0.8 }, uLift: { value: new THREE.Color(0) }, uGain: { value: new THREE.Color(1, 1, 1) }, uSat: { value: 1.05 },
      uTime: toonShared.uTime, uHurt: { value: 0 }, uLow: { value: 0 }, uRush: { value: 0 }, uFlash: { value: new THREE.Vector4(1, 1, 1, 0) }, uRes: toonShared.uRes, uVig: { value: 0.42 }, uWarp: { value: 0 }, uWarpAt: { value: new THREE.Vector2(0.5, 0.5) },
    };
    this.mF = mk(FINAL, this.u);
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mF);
    this.quad.frustumCulled = false;
    this.rt = this.target(4, 4, true);
  }
  private target(w: number, h: number, main = false) {
    return new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: main, stencilBuffer: false, samples: main ? this.opt.samples : 0, generateMipmaps: false });
  }
  configure(o: PostOpt) { this.opt = o; this.rt.dispose(); this.rt = this.target(this.w, this.h, true); this.size(this.w, this.h); }
  /** ขนาดเป็นพิกเซลจริง */
  size(w: number, h: number) {
    this.w = Math.max(4, Math.floor(w)); this.h = Math.max(4, Math.floor(h));
    this.rt.setSize(this.w, this.h);
    for (const m of this.mips) m.dispose();
    this.mips = [];
    let a = this.w >> 1, b = this.h >> 1;
    for (let i = 0; i < this.opt.levels && a > 6 && b > 6; i++) { this.mips.push(this.target(a, b)); a >>= 1; b >>= 1; }
    toonShared.uRes.value.set(this.w, this.h);
  }
  mood(m: Mood) {
    (this.u.uLift!.value as THREE.Color).setHex(m.lift); (this.u.uGain!.value as THREE.Color).setHex(m.gain);
    this.u.uSat!.value = m.sat; this.u.uBloom!.value = m.bloom;
  }
  private pass(m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget | null) {
    this.quad.material = m; this.gl.setRenderTarget(to); this.gl.render(this.quad, this.cam);
  }
  render(scene: THREE.Scene, cam: THREE.Camera) {
    const g = this.gl, auto = g.autoClear;
    g.setRenderTarget(this.rt); g.autoClear = true; g.render(scene, cam);
    g.autoClear = false;
    if (this.opt.bloom && this.mips.length) {
      const M = this.mips;
      this.mB.uniforms.t!.value = this.rt.texture; (this.mB.uniforms.px!.value as THREE.Vector2).set(0.9 / this.w, 0.9 / this.h);
      this.pass(this.mB, M[0]!);
      for (let i = 1; i < M.length; i++) { this.mD.uniforms.t!.value = M[i - 1]!.texture; (this.mD.uniforms.px!.value as THREE.Vector2).set(1 / M[i - 1]!.width, 1 / M[i - 1]!.height); this.pass(this.mD, M[i]!); }
      for (let i = M.length - 1; i > 0; i--) { this.mU.uniforms.t!.value = M[i]!.texture; (this.mU.uniforms.px!.value as THREE.Vector2).set(1 / M[i]!.width, 1 / M[i]!.height); this.mU.uniforms.k!.value = 0.82; this.pass(this.mU, M[i - 1]!); }
      this.u.bl!.value = M[0]!.texture;
    } else { this.u.bl!.value = null; this.u.uBloom!.value = 0; }
    this.u.t!.value = this.rt.texture;
    this.pass(this.mF, null);
    g.autoClear = auto;
  }
  dispose() { this.rt.dispose(); for (const m of this.mips) m.dispose(); for (const m of [this.mB, this.mD, this.mU, this.mF]) m.dispose(); this.quad.geometry.dispose(); }
}
