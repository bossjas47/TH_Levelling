/** ค่าร่วมของวัสดุเขียนเอง (พื้น น้ำ ฟ้า เอฟเฟกต์): หมอก แสงหลัก และจอหนังใหญ่ */
import * as THREE from 'three';
import type { Mood } from './mood.ts';
import { CLOTH, FLARE, toonShared } from './toon.ts';

export const env = {
  uTime: toonShared.uTime,
  uTheatre: toonShared.uTheatre,
  uRes: toonShared.uRes,
  uPool: toonShared.uPool,
  uPoolBox: toonShared.uPoolBox,
  uPoolGain: toonShared.uPoolGain,
  uFlareP: toonShared.uFlareP,
  uFlareC: toonShared.uFlareC,
  uFogC: { value: new THREE.Color(0x0b0d1c) },
  uFogR: { value: new THREE.Vector2(20, 100) },
  /** แสงที่ผิวราบหงายได้รับ (แสงหลัก + แสงฟ้า) */ uFlat: { value: new THREE.Color(0.5, 0.5, 0.6) },
  uSkyTop: { value: new THREE.Color(0x05060f) },
  uSkyLow: { value: new THREE.Color(0x161a34) },
};

/** GLSL: หมอก + จอหนัง ใช้ปิดท้าย fragment shader ของฉาก */
export const ENV_GLSL = /* glsl */ `
uniform float uTime; uniform vec3 uFogC; uniform vec2 uFogR; uniform vec3 uFlat;
uniform sampler2D uPool; uniform vec4 uPoolBox; uniform float uPoolGain;
${CLOTH}
${FLARE}
float h21( vec2 p ) { p = fract( p * vec2( 123.34, 345.45 ) ); p += dot( p, p + 34.345 ); return fract( p.x * p.y ); }
float n21( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( h21( i ), h21( i + vec2( 1, 0 ) ), f.x ), mix( h21( i + vec2( 0, 1 ) ), h21( i + vec2( 1, 1 ) ), f.x ), f.y ); }
float fbm( vec2 p ) { return n21( p ) * 0.55 + n21( p * 2.03 + 7.1 ) * 0.28 + n21( p * 4.1 + 3.7 ) * 0.17; }
vec3 poolRaw( vec2 w ) { return texture2D( uPool, ( w - uPoolBox.xy ) * uPoolBox.zw ).rgb; }
/** แสงไฟบนพื้น ตัดเป็นวงชั้นแบบอนิเมะ */
vec3 poolBand( vec2 w ) {
  vec3 c = poolRaw( w ); float l = max( c.r, max( c.g, c.b ) );
  vec3 fl = flare( vec3( w.x, 0.0, w.y ) );
  if ( l < 0.004 ) return fl;
  float s = l * 6.0, k = floor( s ), f = s - k, e = fwidth( s ) * 0.75 + 0.03;
  return c * ( mix( l, ( k + smoothstep( 0.5 - e, 0.5 + e, f ) ) / 6.0, 0.7 ) / l ) * uPoolGain + fl;
}
vec3 finish( vec3 c, float depth ) {
  c = mix( c, uFogC, smoothstep( uFogR.x, uFogR.y, depth ) );
  return uTheatre > 0.001 ? mix( c, cloth(), uTheatre ) : c;
}`;

const hemi = new THREE.Color();
export function setEnv(m: Mood) {
  env.uFogC.value.setHex(m.fog);
  env.uFogR.value.set(m.near, m.far);
  // เทียบเท่าผิวหงายใต้วัสดุเซลเชด: (แสงหลัก + แสงฟ้า) / PI
  env.uFlat.value.setHex(m.key).multiplyScalar(m.keyI / Math.PI);
  env.uFlat.value.add(hemi.setHex(m.sky).multiplyScalar((m.amb * 2) / Math.PI));
  env.uSkyTop.value.setHex(m.top);
  env.uSkyLow.value.setHex(m.low);
}
