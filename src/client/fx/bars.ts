/** แถบเลือดเหนือหัว: ทุกตัวในคำสั่งวาดเดียว มีแถบขาวไล่ตามเลือดที่เพิ่งเสีย */
import * as THREE from 'three';
import { toonShared } from '../gfx/toon.ts';

export class Bars {
  readonly mesh: THREE.Mesh;
  private g = new THREE.InstancedBufferGeometry(); private at: THREE.InstancedBufferAttribute[]; private n = 0;
  constructor(private cap = 90) {
    this.g.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0], 3)); this.g.setIndex([0, 1, 2, 0, 2, 3]);
    this.at = ['iA', 'iB', 'iC'].map((k) => { const t = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); t.setUsage(THREE.DynamicDrawUsage); this.g.setAttribute(k, t); return t; }); this.g.instanceCount = 0;
    const m = new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, toneMapped: false, fog: false, uniforms: { uTheatre: toonShared.uTheatre },
      // iA = จุดในโลก + กว้าง  iB = เลือด, เลือดไล่ตาม, จาง, ชนิด(0 ปกติ 1 หัวหน้า 2 เงา 3 ถูกหมายหัว)  iC = สี
      vertexShader: /* glsl */ `attribute vec4 iA; attribute vec4 iB; attribute vec4 iC; varying vec2 vP; varying vec4 vB; varying vec3 vC; varying float vR;
void main() { vP = position.xy + 0.5; vB = iB; vC = iC.rgb; vec4 mv = viewMatrix * vec4( iA.xyz, 1.0 ); float d = clamp( -mv.z, 5.0, 26.0 ) * 0.085; float w = iA.w * d, h = ( iB.w == 1.0 ? 0.17 : 0.105 ) * d; vR = w / h; mv.xy += vec2( position.x * w, position.y * h ); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: /* glsl */ `varying vec2 vP; varying vec4 vB; varying vec3 vC; varying float vR; uniform float uTheatre;
void main() { vec2 q = vec2( vP.x * vR, vP.y ); float s = ( vP.y - 0.5 ) * 0.7; float l = q.x - 0.35 - s, r = vR - 0.35 - q.x + s; float in1 = min( min( l, r ), 1.0 ); if ( in1 < -0.12 ) discard;
  float x = l / max( 0.01, vR - 0.7 ); float b = step( 0.2, vP.y ) * step( vP.y, 0.8 ) * step( 0.0, in1 ); vec3 c = vec3( 0.02, 0.012, 0.03 ); float a = 0.82;
  if ( b > 0.5 ) { vec3 f = vC * ( 0.75 + 0.35 * step( 0.5, vP.y ) ); c = x < vB.x ? f : x < vB.y ? vec3( 0.95, 0.88, 0.8 ) : vec3( 0.07, 0.05, 0.09 ); }
  gl_FragColor = vec4( c, a * vB.z * ( 1.0 - uTheatre ) ); }` });
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 18;
  }
  begin() { this.n = 0; }
  put(x: number, y: number, z: number, w: number, hp: number, lag: number, a: number, kind: number, c: THREE.Color) {
    if (this.n >= this.cap || a <= 0.01) return; const q = this.n++ * 4, [A, B, C] = this.at.map((t) => t.array as Float32Array) as [Float32Array, Float32Array, Float32Array];
    A[q] = x; A[q + 1] = y; A[q + 2] = z; A[q + 3] = w; B[q] = hp; B[q + 1] = lag; B[q + 2] = a; B[q + 3] = kind; C[q] = c.r; C[q + 1] = c.g; C[q + 2] = c.b;
  }
  end() { this.g.instanceCount = this.n; this.mesh.visible = this.n > 0; if (this.n) for (const t of this.at) { t.clearUpdateRanges(); t.addUpdateRange(0, this.n * 4); t.needsUpdate = true; } }
}
