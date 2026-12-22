/** ท้องฟ้าของแต่ละฉาก วาดด้วยสูตรทั้งหมด: กรุงเทพใต้รอยแยก ถ้ำมืด จันทร์ยักษ์ ป่ากลับหัว ลูกแก้วครึ่งดวง */
import * as THREE from 'three';
import { ENV_GLSL, env } from './env.ts';

const KIND: Record<string, number> = { hub: 0, duel: 0, studio: 0, E: 1, D: 1, C: 1, B: 2, A: 3, S: 4 };
const FRAG = /* glsl */ `
varying vec3 vD; uniform vec3 uSkyTop; uniform vec3 uSkyLow; uniform vec3 uTint;
${ENV_GLSL}
float jag( float u ) { return ( abs( fract( u * 2.1 ) - 0.5 ) - 0.25 ) * 0.34 + ( abs( fract( u * 5.3 + 0.2 ) - 0.5 ) - 0.25 ) * 0.17 + ( abs( fract( u * 13.0 + 0.7 ) - 0.5 ) - 0.25 ) * 0.06; }
float stars( vec3 d ) { vec3 a = abs( d ); vec2 p = a.x > a.y && a.x > a.z ? d.yz / d.x : a.y > a.z ? d.xz / d.y : d.xy / d.z; p *= 38.0; vec2 i = floor( p ); float h = h21( i + floor( d.xy * 0.0 ) ); vec2 f = fract( p ) - 0.5 - ( vec2( h21( i + 3.1 ), h21( i + 9.7 ) ) - 0.5 ) * 0.7; float tw = 0.6 + 0.4 * sin( uTime * ( 1.0 + h * 3.0 ) + h * 40.0 ); return step( 0.86, h ) * smoothstep( 0.10, 0.02, length( f ) ) * tw; }
/** รอยแยก: เส้นหยักเรืองแสงพาดฟ้า */
vec3 rift( vec3 d, vec3 c ) {
  float u = atan( d.x, d.z ), v = asin( clamp( d.y, -1.0, 1.0 ) );
  float s = u * 0.62 + 0.25, y = 0.62 + s * 0.42 + jag( s ) * 0.8, L = smoothstep( 1.05, 0.35, abs( s - 0.05 ) );
  float w = 0.030 * L * ( 0.55 + 0.9 * abs( sin( s * 9.0 ) ) ), e = abs( v - y ) - w;
  vec3 vio = vec3( 0.52, 0.24, 1.0 );
  c += vio * ( 0.42 * exp( -max( e, 0.0 ) * 11.0 ) + 0.16 * exp( -max( e, 0.0 ) * 3.6 ) ) * L;
  float in1 = smoothstep( 0.004, -0.006, e ) * step( 0.02, L );
  float fl = fbm( vec2( s * 9.0 + uTime * 0.05, ( v - y ) * 46.0 - uTime * 0.25 ) );
  c = mix( c, mix( vec3( 0.95, 0.78, 1.5 ), vec3( 0.42, 0.14, 0.95 ), smoothstep( 0.3, 0.75, fl ) ) * 1.5, in1 );
  // กิ่งแตก
  for ( int i = 0; i < 3; i++ ) { float k = float( i ); float s0 = -0.35 + k * 0.33; float t = ( v - ( 0.62 + s0 * 0.42 ) ) * ( mod( k, 2.0 ) < 0.5 ? -1.0 : 1.0 ); float x = s - s0 - jag( t * 2.7 + k ) * 0.34 - t * 0.35; float b = step( 0.0, t ) * smoothstep( 0.42, 0.0, t ); c += vio * b * ( 0.9 * smoothstep( 0.009, 0.0, abs( x ) - 0.003 * b ) + 0.22 * exp( -abs( x ) * 32.0 ) ); }
  return c;
}
void main() {
  vec3 d = normalize( vD ); float h = d.y;
  vec3 c = mix( uSkyLow, uSkyTop, smoothstep( -0.02, 0.62, h ) );
  #if KIND == 0
    float st = stars( d ) * smoothstep( 0.12, 0.5, h );
    c += st * vec3( 0.75, 0.82, 1.0 );
    c = rift( d, c );
    vec3 md = normalize( vec3( -0.62, 0.50, 0.42 ) ); float mr = distance( d, md );
    float moon = smoothstep( 0.066, 0.063, mr ); c = mix( c, vec3( 1.25, 1.2, 1.05 ) - 0.32 * smoothstep( 0.45, 0.62, fbm( d.xy * 38.0 ) ), moon ); c += vec3( 0.5, 0.55, 0.8 ) * exp( -mr * 9.0 ) * 0.32;
    if ( h > 0.015 ) { vec2 p = d.xz / ( h + 0.13 ) * 1.5 + uTime * vec2( 0.006, 0.003 ); float f = fbm( p ) + 0.12 * fbm( p * 3.1 ); float a = smoothstep( 0.50, 0.53, f ), b = smoothstep( 0.60, 0.63, f ); vec3 cl = mix( uSkyLow * 1.25 + vec3( 0.03, 0.02, 0.05 ), uSkyTop * 1.6 + vec3( 0.012, 0.012, 0.03 ), b ); c = mix( c, cl, a * smoothstep( 0.015, 0.16, h ) * 0.82 ); }
    c += vec3( 0.34, 0.16, 0.10 ) * exp( -max( h, 0.0 ) * 11.0 ) * 0.8;
  #elif KIND == 1
    float f = fbm( vec2( atan( d.x, d.z ) * 3.0, h * 5.0 - uTime * 0.02 ) );
    c = mix( uSkyLow * 0.8, uSkyTop, smoothstep( -0.1, 0.45, h ) ) + uTint * 0.05 * smoothstep( 0.45, 0.8, f ) * smoothstep( 0.6, 0.0, h );
  #elif KIND == 2
    c += stars( d ) * smoothstep( 0.15, 0.5, h ) * 0.7;
    vec3 md = normalize( vec3( 0.10, 0.42, 1.0 ) ); float mr = distance( d, md ), cr = fbm( d.xy * 9.0 + 3.0 );
    c += vec3( 0.18, 0.55, 0.75 ) * exp( -max( mr - 0.34, 0.0 ) * 5.0 ) * 0.55;
    c = mix( c, vec3( 0.62, 1.02, 1.12 ) - smoothstep( 0.46, 0.50, cr ) * 0.20 - smoothstep( 0.58, 0.61, cr ) * 0.14, smoothstep( 0.342, 0.336, mr ) );
    vec2 p = d.xz / ( abs( h ) + 0.16 ); float cl = smoothstep( 0.54, 0.57, fbm( p * 1.1 + uTime * 0.01 ) ); c = mix( c, uSkyLow * 0.55, cl * 0.75 * smoothstep( 0.02, 0.2, h ) );
  #elif KIND == 3
    // ป่ากลับหัว: ยอดไม้ห้อยลงจากฟ้า แสงทองลอดราก
    float u = atan( d.x, d.z ); c = mix( vec3( 0.30, 0.17, 0.36 ), uSkyTop, smoothstep( -0.2, 0.9, h ) );
    c += vec3( 0.95, 0.62, 0.22 ) * exp( -abs( h - 0.12 ) * 5.0 ) * 0.42; c += stars( d ) * smoothstep( 0.25, 0.0, h ) * vec3( 1.0, 0.86, 0.55 );
    for ( int i = 0; i < 3; i++ ) { float k = float( i ); float y = 0.92 - k * 0.17 - 0.16 * n21( vec2( u * ( 7.0 + k * 5.0 ) + k * 9.0, k ) ) - 0.05 * n21( vec2( u * 46.0, k * 3.0 ) ); c = mix( c, mix( vec3( 0.03, 0.018, 0.07 ), vec3( 0.20, 0.10, 0.26 ), k * 0.42 ), smoothstep( y - 0.004, y + 0.004, h ) ); }
  #else
    // ลูกแก้วบาดาลถูกกลืนครึ่งดวง
    c += vec3( 0.02, 0.05, 0.12 ) * fbm( d.xz * 3.0 + uTime * 0.03 );
    vec3 md = normalize( vec3( 0.0, 0.52, 1.0 ) ); float mr = distance( d, md ), bite = distance( d, normalize( md + vec3( 0.13, 0.09, 0.0 ) ) );
    float disc = smoothstep( 0.212, 0.207, mr ), eat = smoothstep( 0.198, 0.204, bite );
    c += vec3( 0.9, 0.16, 0.08 ) * exp( -max( mr - 0.2, 0.0 ) * 6.0 ) * 0.42;
    c = mix( c, vec3( 0.02, 0.008, 0.015 ), disc * ( 1.0 - eat ) ); c = mix( c, mix( vec3( 1.5, 0.42, 0.18 ), vec3( 0.85, 0.12, 0.07 ), smoothstep( 0.35, 0.65, fbm( d.xy * 14.0 + uTime * 0.05 ) ) ), disc * eat );
    float ca = pow( abs( sin( d.x * 21.0 + fbm( d.xz * 6.0 + uTime * 0.1 ) * 7.0 ) ), 14.0 ); c += vec3( 0.05, 0.16, 0.30 ) * ca * smoothstep( 0.2, 0.9, h );
  #endif
  gl_FragColor = vec4( uTheatre > 0.001 ? mix( c, cloth(), uTheatre ) : c, 1.0 );
}`;

export function makeSky(mood: string, tint = '#ffffff'): THREE.Mesh {
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: false, defines: { KIND: KIND[mood] ?? 1 },
    uniforms: { ...env, uTint: { value: new THREE.Color(tint) } },
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * mat4( mat3( modelViewMatrix ) ) * vec4( position, 1.0 ); gl_Position = p.xyww; }',
    fragmentShader: FRAG,
  });
  const s = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 20), m);
  s.frustumCulled = false; s.renderOrder = -10; s.matrixAutoUpdate = false;
  return s;
}

/** ฝน ฝุ่น ใบไม้ ละอองแสง: จุดลอยรอบกล้อง คำนวณในการ์ดจอทั้งหมด */
interface WeatherDef { n: number; color: string; size: [number, number]; fall: number; sway: number; streak?: number; box: number; glow: number; a: number }
const WEATHER: Record<string, WeatherDef> = {
  hub: { n: 420, color: '#9fb4e8', size: [0.012, 0.012], fall: 13, sway: 0.2, streak: 0.55, box: 26, glow: 0.55, a: 0.30 },
  E: { n: 260, color: '#a8ffd0', size: [0.012, 0.012], fall: 11, sway: 0.1, streak: 0.42, box: 20, glow: 0.6, a: 0.26 },
  D: { n: 170, color: '#ffe2b0', size: [0.022, 0.022], fall: 0.16, sway: 0.6, box: 20, glow: 0.8, a: 0.42 },
  C: { n: 200, color: '#d8a0ff', size: [0.024, 0.024], fall: -0.55, sway: 0.4, box: 20, glow: 1.5, a: 0.65 },
  B: { n: 130, color: '#ffe08a', size: [0.034, 0.034], fall: -0.12, sway: 1.7, box: 22, glow: 1.9, a: 0.85 },
  A: { n: 170, color: '#ffdf8a', size: [0.045, 0.028], fall: 0.75, sway: 1.5, box: 24, glow: 1.25, a: 0.8 },
  S: { n: 200, color: '#7fd0ff', size: [0.026, 0.026], fall: -0.75, sway: 0.5, box: 22, glow: 0.9, a: 0.5 },
  duel: { n: 140, color: '#ffb35a', size: [0.028, 0.028], fall: -0.9, sway: 0.9, box: 22, glow: 1.7, a: 0.8 },
};
export function makeWeather(mood: string, scale = 1): THREE.Mesh | null {
  const w = WEATHER[mood];
  if (!w || scale <= 0) return null;
  const n = Math.max(8, Math.round(w.n * scale)), g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const r = new Float32Array(n * 4); for (let i = 0; i < r.length; i++) r[i] = Math.random();
  g.setAttribute('iR', new THREE.InstancedBufferAttribute(r, 4)); g.instanceCount = n;
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false,
    uniforms: { uTime: env.uTime, uTheatre: env.uTheatre, uC: { value: new THREE.Color(w.color).multiplyScalar(w.glow) }, uS: { value: new THREE.Vector2(w.size[0], w.streak ?? w.size[1]) }, uF: { value: new THREE.Vector4(w.fall, w.sway, w.box, w.a) } },
    vertexShader: /* glsl */ `attribute vec4 iR; uniform float uTime; uniform vec2 uS; uniform vec4 uF; varying vec2 vP; varying float vA;
      void main() { float B = uF.z; vec3 o = iR.xyz * B; o.y -= uTime * uF.x * ( 0.75 + iR.w * 0.5 ); o.x += sin( uTime * ( 0.4 + iR.w ) + iR.z * 40.0 ) * uF.y; o.z += cos( uTime * ( 0.3 + iR.y ) + iR.x * 40.0 ) * uF.y;
        vec3 p = mod( o - cameraPosition + B * 0.5, vec3( B ) ) - B * 0.5; vP = position.xy; vec3 w = cameraPosition + p;
        vA = uF.w * smoothstep( B * 0.5, B * 0.28, length( p.xz ) ) * smoothstep( 0.5, 1.6, length( p ) ) * step( 0.0, w.y );
        vec4 mv = viewMatrix * vec4( w, 1.0 );
        ${w.streak ? 'mv = viewMatrix * vec4( w + vec3( 0.0, position.y * uS.y, 0.0 ), 1.0 ); mv.x += position.x * uS.x;' : 'mv.xy += position.xy * uS * ( 0.5 + iR.w );'}
        gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform vec3 uC; uniform float uTheatre; varying vec2 vP; varying float vA; void main() { float a = ${w.streak ? '( 1.0 - abs( vP.x ) ) * smoothstep( 1.0, 0.2, abs( vP.y ) )' : 'smoothstep( 1.0, 0.1, length( vP ) )'}; gl_FragColor = vec4( uC * a * vA * ( 1.0 - uTheatre ), 1.0 ); }`,
  });
  const o = new THREE.Mesh(g, m);
  o.frustumCulled = false; o.renderOrder = 6;
  return o;
}
