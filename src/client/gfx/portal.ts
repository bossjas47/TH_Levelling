/** ประตูเกต ม่านหนังกั้นห้อง เงาใต้ตัว และแท่นกลไก */
import * as THREE from 'three';
import { ENV_GLSL, env } from './env.ts';
import { puppetTexture } from './puppet.ts';
import { toonShared } from './toon.ts';

const V = /* glsl */ `varying vec2 vUv; varying vec3 vW; varying float vZ; void main() { vUv = uv; vec4 w = modelMatrix * vec4( position, 1.0 ); vW = w.xyz; vec4 mv = viewMatrix * w; vZ = -mv.z; gl_Position = projectionMatrix * mv; }`;

/** วังวนในเกต: ลายหมุนแบบน้ำหมึกตัดชั้น ขอบสว่างจัด  hot = เกตคลั่ง */
export function makePortal(color: string, w = 4, h = 5.5): THREE.Mesh {
  const m = new THREE.ShaderMaterial({
    transparent: true, side: THREE.DoubleSide, depthWrite: false, toneMapped: false, fog: false,
    uniforms: { ...env, uSee: toonShared.uSee, uC: { value: new THREE.Color(color) }, uOpen: { value: 1 }, uHot: { value: 0 }, uR: { value: new THREE.Vector2(w / 2, h) } }, vertexShader: V,
    fragmentShader: /* glsl */ `varying vec2 vUv; varying vec3 vW; varying float vZ; uniform vec3 uC; uniform float uOpen; uniform float uHot; uniform vec2 uR; uniform vec4 uSee;
${ENV_GLSL}
void main() {
  vec2 q = vec2( ( vUv.x - 0.5 ) * 2.0 * uR.x, ( vUv.y - 0.47 ) * uR.y ); vec2 e = q / vec2( uR.x * 0.98, uR.y * 0.52 ); float r = length( e ), a = atan( e.y, e.x );
  float sw = a * 1.0 + ( 1.0 - r ) * 3.4 - uTime * ( 0.9 + uHot ); vec2 p = vec2( cos( sw ), sin( sw ) ) * r * 2.6;
  float n = fbm( p + vec2( 0.0, uTime * 0.12 ) ), f = fbm( p * 1.9 - uTime * 0.17 + n );
  float edge = 1.0 - 0.13 * ( n21( vec2( a * 2.6 + 9.0, uTime * 1.6 ) ) + 0.5 * n21( vec2( a * 7.0, uTime * 2.6 ) ) );
  float in1 = smoothstep( edge, edge - 0.02, r * ( 2.0 - uOpen ) ); if ( in1 < 0.01 ) discard;
  vec3 c = mix( uC * 0.05, uC * 0.42, step( 0.47, n ) ); c = mix( c, uC * 1.05, step( 0.56, f ) ); c = mix( c, vec3( 1.0 ) * 0.5 + uC * 1.5, smoothstep( 0.63, 0.66, f ) );
  c = mix( c, vec3( 0.004, 0.002, 0.010 ), smoothstep( 0.62, 0.18, r ) * ( 0.62 + 0.38 * step( n, 0.52 ) ) );
  c += ( uC * 1.7 + 0.35 ) * smoothstep( edge - 0.13, edge - 0.02, r );
  // ตัวเราอยู่หลังประตู: เปิดช่องให้มองทะลุเห็นตัวเอง
  if ( uSee.w > 0.0 && vZ < uSee.z - 0.25 ) in1 *= 1.0 - 0.86 * smoothstep( 1.25, 0.6, length( ( gl_FragCoord.xy - uSee.xy ) * vec2( 1.0, 0.75 ) ) / uSee.w );
  gl_FragColor = vec4( mix( c, vec3( 0.02, 0.01, 0.01 ), uTheatre ), in1 );
}`,
  });
  const g = new THREE.PlaneGeometry(w, h); g.translate(0, h / 2, 0);
  const o = new THREE.Mesh(g, m); o.renderOrder = 3;
  return o;
}

/** ม่านหนังใหญ่กั้นประตูห้อง: คลี่ลงมาตอนปะทะ ม้วนขึ้นเมื่อปลอดภัย */
export class Curtain {
  readonly mesh: THREE.Mesh;
  private u: { value: number };
  target = 0; private v = 0;
  constructor(readonly door: { x: number; z: number; yaw: number; w: number }, h = 5) {
    this.u = { value: 0 };
    const m = new THREE.ShaderMaterial({
      transparent: true, side: THREE.DoubleSide, toneMapped: false, fog: false, uniforms: { ...env, uK: this.u, uW: { value: new THREE.Vector2(door.w, h) }, uPup: { value: puppetTexture() }, uSeed: { value: Math.abs(Math.sin(door.x * 12.9 + door.z * 78.2)) } }, vertexShader: V,
      fragmentShader: /* glsl */ `varying vec2 vUv; varying vec3 vW; varying float vZ; uniform float uK; uniform vec2 uW; uniform sampler2D uPup; uniform float uSeed;
${ENV_GLSL}
void main() {
  float bottom = 1.0 - uK; if ( vUv.y < bottom ) discard;
  vec2 p = vec2( ( vUv.x - 0.5 ) * uW.x, ( vUv.y - bottom ) * uW.y ); float fall = p.y;
  float fold = sin( vUv.x * 60.0 + sin( vUv.y * 5.0 + uTime ) * 0.8 ) * 0.5 + 0.5;
  float g = exp( -length( ( vUv - vec2( 0.5, 0.45 ) ) * vec2( 1.7, 1.3 ) ) * 1.9 );
  vec3 c = mix( vec3( 0.17, 0.03, 0.01 ), vec3( 1.02, 0.46, 0.12 ), g ) * ( 0.84 + 0.16 * fold ) * ( 0.94 + 0.06 * sin( uTime * 7.0 + sin( uTime * 3.1 ) * 2.0 ) );
  // เงาหนังเดินผ่านหลังม่าน
  float s = 0.0; for ( int i = 0; i < 3; i++ ) { float k = float( i ), dir = mod( k, 2.0 ) < 0.5 ? 1.0 : -1.0, wid = 3.1 + k * 0.35; float x = mod( uTime * ( 0.32 + k * 0.1 ) * dir + k * 3.7 + uSeed * 5.0, uW.x + 5.0 ) - uW.x * 0.5 - 2.5;
    vec2 q = vec2( ( p.x - x ) * dir / wid + 0.5, ( vUv.y * uW.y - 0.42 - abs( sin( uTime * 2.6 + k * 2.0 ) ) * 0.07 ) / wid + 0.05 ); if ( q.x > 0.01 && q.x < 0.99 && q.y > 0.0 && q.y < 1.0 ) s = max( s, texture2D( uPup, vec2( ( floor( mod( k + uSeed * 4.0, 4.0 ) ) + q.x ) * 0.25, q.y ) ).r ); }
  c = mix( c, vec3( 0.03, 0.006, 0.008 ), smoothstep( 0.3, 0.6, s ) * 0.88 );
  float hem = smoothstep( 0.34, 0.30, fall ); c = mix( c, vec3( 0.045, 0.014, 0.018 ), hem ); c += vec3( 1.7, 0.95, 0.30 ) * smoothstep( 0.03, 0.0, abs( fall - 0.33 ) );
  c = mix( c, vec3( 0.045, 0.014, 0.018 ), smoothstep( 0.30, 0.18, 0.0 + min( vUv.x, 1.0 - vUv.x ) * uW.x ) );
  gl_FragColor = vec4( finish( c, vZ ), 1.0 );
}`,
    });
    const g = new THREE.PlaneGeometry(door.w, h); g.translate(0, h / 2, 0);
    this.mesh = new THREE.Mesh(g, m); this.mesh.position.set(door.x, 0, door.z); this.mesh.rotation.y = door.yaw; this.mesh.visible = false;
  }
  update(dt: number) {
    if (this.v === this.target) return;
    this.v = this.target > this.v ? Math.min(this.target, this.v + dt * 2.6) : Math.max(this.target, this.v - dt * 1.7);
    this.u.value = this.v * this.v * (3 - 2 * this.v); this.mesh.visible = this.v > 0.01;
  }
}

/** เงากลมใต้ตัวทุกตัว */
export class Blobs {
  readonly mesh: THREE.InstancedMesh;
  private n = 0;
  constructor(private cap = 96) {
    const g = new THREE.PlaneGeometry(2, 2); g.rotateX(-Math.PI / 2);
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, fog: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -20, uniforms: { uTheatre: env.uTheatre }, vertexShader: 'varying vec2 vP; void main() { vP = position.xz; gl_Position = projectionMatrix * viewMatrix * modelMatrix * instanceMatrix * vec4( position, 1.0 ); }', fragmentShader: 'varying vec2 vP; uniform float uTheatre; void main() { float r = length( vP ); float a = smoothstep( 1.0, 0.86, r ) * 0.30 + smoothstep( 0.80, 0.0, r ) * 0.38; gl_FragColor = vec4( 0.012, 0.008, 0.022, a * ( 1.0 - uTheatre ) ); }' });
    this.mesh = new THREE.InstancedMesh(g, m, cap); this.mesh.frustumCulled = false; this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.mesh.count = 0; this.mesh.renderOrder = 1;
  }
  begin() { this.n = 0; }
  put(x: number, y: number, z: number, r: number, lift = 0) {
    if (this.n >= this.cap) return;
    const a = this.mesh.instanceMatrix.array as Float32Array, o = this.n++ * 16, k = r / (1 + Math.max(0, lift) * 0.35);
    a.fill(0, o, o + 16); a[o] = k; a[o + 5] = 1; a[o + 10] = k; a[o + 12] = x; a[o + 13] = y + 0.035; a[o + 14] = z; a[o + 15] = 1;
  }
  end() { this.mesh.count = this.n; this.mesh.visible = this.n > 0; const im = this.mesh.instanceMatrix; im.clearUpdateRanges(); im.addUpdateRange(0, this.n * 16); im.needsUpdate = true; }
}
