/** ฉากนอกเกม: กล้องบินเหนือพระนครหลังหน้าแรก และโรงหนังใหญ่สำหรับสร้างตัวละคร */
import * as THREE from 'three';
import type { ClassId } from '../../shared/data/classes.ts';
import { AURAS, type Look } from '../../shared/data/look.ts';
import { Avatar, loadKit } from '../gfx/avatar.ts';
import { setEnv } from '../gfx/env.ts';
import { applyMood, makeLights, MOODS } from '../gfx/mood.ts';
import { toonShared } from '../gfx/toon.ts';
import type { View } from '../gfx/view.ts';
import type { HubStage } from './stage.ts';

/** กล้องลอยช้า ๆ ผ่านจุดสวยของเมือง */
const SHOTS: [number, number, number, number, number, number, number, number, number][] = [
  // จาก x,y,z → ไป x,y,z  มอง x,y,z
  [-98, 13.5, -122, -58, 9.5, -90, -145, 26, 82], [16, 3.4, 49, -6, 2.7, 51.5, -36, 8.6, 50.5], [22, 17, -14, 4, 23, -32, 52, 14, -42], [88, 4.6, 36, 74, 9, 44, 82, 8.6, 73], [-102, 6, 44, -92, 3.2, 8, -70, 34, -145], [-150, 18, -44, -146, 13, -4, -120, 13, 120],
];
export class Flyover {
  readonly scene: THREE.Scene; private t = 0; private i = 0; private from = new THREE.Vector3(); private to = new THREE.Vector3(); private look = new THREE.Vector3();
  constructor(private view: View, private st: HubStage) { this.scene = st.scene; st.enter(view); this.i = Math.floor(Math.random() * SHOTS.length); }
  update(real: number) {
    const S = SHOTS[this.i % SHOTS.length]!, L = 15; this.t += real; if (this.t > L) { this.t = 0; this.i++; } const k = this.t / L, c = this.view.cam; this.from.set(S[0], S[1], S[2]); this.to.set(S[3], S[4], S[5]); this.look.set(S[6], S[7], S[8]);
    c.position.lerpVectors(this.from, this.to, k * k * (3 - 2 * k)); c.up.set(0, 1, 0); c.lookAt(this.look); if (Math.abs(c.fov - 46) > 0.1) { c.fov = 46; c.updateProjectionMatrix(); }
    const f = Math.min(1, this.t / 1.1, (L - this.t) / 1.1), u = this.view.post.u.uFlash!.value as THREE.Vector4; u.set(0.006, 0.004, 0.012, 1 - Math.max(0, Math.min(1, f)));
    this.view.aim(); this.st.blobs.begin(); this.st.update(real, c, this.view.fr, { x: this.look.x, z: this.look.z }); this.st.blobs.end();
  }
  leave() { (this.view.post.u.uFlash!.value as THREE.Vector4).set(0, 0, 0, 0); }
}

const CLOTH_F = /* glsl */ `varying vec2 vUv; uniform float uTime; uniform vec3 uC;
float h( vec2 p ) { p = fract( p * vec2( 123.34, 345.45 ) ); p += dot( p, p + 34.345 ); return fract( p.x * p.y ); }
void main() {
  vec2 p = ( vUv - vec2( 0.5, 0.45 ) ) * vec2( 1.7, 1.0 ); float d = length( p ), fl = 0.95 + 0.05 * sin( uTime * 6.1 + sin( uTime * 2.7 ) * 2.4 );
  vec3 c = mix( vec3( 1.25, 0.6, 0.17 ), vec3( 0.4, 0.095, 0.02 ), smoothstep( 0.02, 0.34, d ) ); c = mix( c, vec3( 0.018, 0.005, 0.006 ), smoothstep( 0.27, 0.62, d ) );
  c *= 0.93 + 0.07 * sin( vUv.x * 38.0 + sin( vUv.y * 5.0 + uTime * 0.35 ) * 1.3 ); c *= 0.965 + 0.035 * step( 0.5, fract( vUv.x * 420.0 ) ) + 0.02 * step( 0.5, fract( vUv.y * 240.0 ) );
  vec2 b = min( vUv, 1.0 - vUv ) * vec2( 11.0, 5.8 ); float e = min( b.x, b.y ); vec2 q = vec2( vUv.x * 11.0, vUv.y * 5.8 ) * 2.6; vec2 g = fract( q ) - 0.5; float lot = step( abs( g.x ) + abs( g.y ), 0.3 ) - step( abs( g.x ) + abs( g.y ), 0.14 );
  float rim = step( e, 0.44 ); c = mix( c, c * ( 0.1 + 0.85 * lot * step( 0.03, e ) * step( e, 0.4 ) ), rim ); c = mix( c, uC * 0.28, 0.13 * smoothstep( 0.1, 0.7, d ) );
  gl_FragColor = vec4( c * fl, 1.0 );
}`;
const FLOOR_F = /* glsl */ `varying vec2 vUv; uniform vec3 uC; uniform float uTime;
void main() { vec2 p = ( vUv - 0.5 ) * 2.0; float d = length( p ); vec3 c = mix( vec3( 0.075, 0.024, 0.011 ), vec3( 0.006, 0.003, 0.006 ), smoothstep( 0.04, 0.5, d ) ); float pl = step( 0.94, fract( p.x * 9.0 ) ); c *= 1.0 - pl * 0.5; float r = abs( d - 0.115 ); c += uC * 0.5 * smoothstep( 0.0035, 0.0, r ) + uC * 0.05 * smoothstep( 0.12, 0.0, d ); gl_FragColor = vec4( c, 1.0 ); }`;
const V_ = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }';

/** ห้องแต่งตัว: ตัวจริงยืนหน้าผ้าอำพัน เงาหนังใหญ่ยักษ์ขยับตามอยู่ข้างหลัง */
export class Studio {
  readonly scene = new THREE.Scene(); private av: Avatar | null = null; private big: Avatar | null = null; private n = 0; private cls = '' as ClassId | ''; private look!: Look; private c = new THREE.Color(); private U = { uC: { value: this.c }, uTime: toonShared.uTime };
  spin = 0.35; zoom = 0; private z = 0; private y = 0.35; private busy = 0; private idleT = 0; private leather: THREE.MeshBasicMaterial;
  constructor(private view: View) {
    applyMood('studio', makeLights(this.scene), this.scene); this.scene.fog = null; this.scene.background = new THREE.Color(0x020103); this.enter();
    const cloth = new THREE.Mesh(new THREE.PlaneGeometry(12, 6.4), new THREE.ShaderMaterial({ vertexShader: V_, fragmentShader: CLOTH_F, uniforms: this.U })); cloth.position.set(0, 2.7, -2.6);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(16, 16).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ vertexShader: V_, fragmentShader: FLOOR_F, uniforms: this.U })); this.scene.add(cloth, floor);
    const wood = new THREE.MeshBasicMaterial({ color: 0x0a0405 }); for (const [w, h, x, y] of [[0.24, 6.4, -6.05, 3.1], [0.24, 6.4, 6.05, 3.1], [12.3, 0.26, 0, 5.85]] as const) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.24), wood); m.position.set(x, y, -2.5); this.scene.add(m); }
    // หนังใหญ่: ดำทึบมีรูฉลุให้แสงลอด
    this.leather = new THREE.MeshBasicMaterial({ color: 0x090302 }); this.leather.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP = position;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <opaque_fragment>', 'vec2 q = vP.xy * vec2( 9.0, 6.4 ); q.x += step( 1.0, mod( q.y, 2.0 ) ) * 0.5; vec2 g = fract( q ) - 0.5; g.x *= 1.5; float k = pow( abs( g.x ), 0.75 ) + pow( abs( g.y ), 0.75 ); float w = fwidth( k ) + 0.01; float hole = smoothstep( 0.42 + w, 0.42 - w, k ) * smoothstep( 0.24 - w, 0.24 + w, k ) + smoothstep( 0.13 + w, 0.13 - w, k ); outgoingLight = mix( outgoingLight, vec3( 0.95, 0.36, 0.08 ), hole * 0.62 * smoothstep( 1.62, 1.45, vP.y ) );\n#include <opaque_fragment>');
    };
  }
  enter() { setEnv(MOODS.studio!); this.view.mood(MOODS.studio!); this.view.cam.far = 60; toonShared.uPoolGain.value = 0; (this.view.post.u.uFlash!.value as THREE.Vector4).set(0, 0, 0, 0); }
  async set(cls: ClassId, look: Look, act = true) {
    this.look = { ...look }; this.c.set(AURAS[look.aura]!.hex); if (cls === this.cls) { this.av?.dress(this.look); this.big?.dress(this.look); this.black(); return; }
    this.cls = cls; const n = ++this.n, kit = await loadKit(cls); if (n !== this.n) return; this.av?.dispose(); this.big?.dispose(); const a = new Avatar(kit, this.look, { outline: this.view.q.outline, face: 1024 }), b = new Avatar(kit, this.look, { outline: false, face: 64 }); this.av = a; this.big = b; a.group.rotation.y = this.y; this.scene.add(a.group, b.group);
    b.group.scale.set(2.35, 2.35, 0.02); b.group.position.set(-0.5, -0.12, -2.5); this.black(); a.play('cidle', { fade: 0 }); b.play('cidle', { fade: 0 }); if (act) this.demo('a1');
  }
  private black() { this.big?.group.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.material = this.leather; }); }
  /** ลองท่าของอาชีพ */
  demo(a: string) { if (!this.av) return; const d = this.av.play(a, { loop: false, fade: 0.08, restart: true }); this.big!.play(a, { loop: false, fade: 0.08, restart: true }); if (a === 'ult' || a[0] === 's') this.av.express(2, d); this.busy = d; }
  smile() { this.av?.express(3, 1.6); }
  update(real: number) {
    const c = this.view.cam, wide = c.aspect > 1.05; this.y += (this.spin - this.y) * Math.min(1, real * 9); this.z += (this.zoom - this.z) * Math.min(1, real * 7); if (this.busy > 0 && (this.busy -= real) <= 0) { this.av?.play('cidle', { fade: 0.22 }); this.big?.play('cidle', { fade: 0.22 }); }
    if (this.av) { this.av.group.rotation.y = this.y; this.big!.group.rotation.y = 0; this.av.update(real); this.big!.update(real); } this.idleT += real; const k = this.z, D = (wide ? 4.5 : 6.4) * (1 - k) + (wide ? 1.35 : 1.7) * k, H = 1.12 * (1 - k) + 1.6 * k;
    c.position.set(Math.sin(this.idleT * 0.23) * 0.07, H + 0.1 + Math.sin(this.idleT * 0.31) * 0.02, D); c.up.set(0, 1, 0); c.lookAt(0, H - (wide ? 0.02 : 0.12) * (1 - k), 0); if (Math.abs(c.fov - 38) > 0.1) { c.fov = 38; c.updateProjectionMatrix(); } this.view.aim();
  }
  dispose() { this.n++; this.av?.dispose(); this.big?.dispose(); this.scene.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.geometry.dispose(); }); this.scene.clear(); }
}
