/** วัสดุเซลเชดของเกม: แสงตัดเป็นชั้น + ขอบเรือง + ช่องสีเรืองแสง + ร่าง "เงาหนังใหญ่" */
import * as THREE from 'three';
import { makePierceTexture } from './pattern.ts';

export const SLOTS = 32;
export const GLOW0 = 24;
/** ช่องสี 20-23 = โลหะ/แล็กเกอร์ (มีไฮไลต์คมแบบอนิเมะ) */
export const GLOSS0 = 20;

export const toonShared = {
  uTime: { value: 0 },
  uRim: { value: new THREE.Color(0xa9b8ff) },
  uShadeA: { value: new THREE.Color(0.46, 0.4, 0.62) },
  uShadeB: { value: new THREE.Color(0.2, 0.16, 0.36) },
  uPierce: { value: null as THREE.Texture | null },
  uGlowGain: { value: 1.6 },
  uGlossTint: { value: new THREE.Color(0xdfe6ff) },
  /** แผนที่แสงไฟของฉาก (มองจากบน) กรอบ = x0, z0, 1/กว้าง, 1/ยาว */
  uPool: { value: null as THREE.Texture | null },
  uPoolBox: { value: new THREE.Vector4(0, 0, 0, 0) },
  uPoolGain: { value: 0 },
  /** 0..1 ภาพทั้งจอกลายเป็นจอหนังใหญ่: ฉากเป็นผ้าย้อนแสง ตัวละครเป็นเงาฉลุ */
  uTheatre: { value: 0 },
  uRes: { value: new THREE.Vector2(1280, 720) },
  /** มองทะลุตัวใหญ่ที่มาบังเรา: จุดกลางตัวบนจอ (พิกเซล) ความลึก รัศมี (0 = ปิด) */
  uSee: { value: new THREE.Vector4() },
  /** แสงวาบจากสกิล 4 ดวง: ตำแหน่ง+รัศมี / สี */
  uFlareP: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) },
  uFlareC: { value: [0, 1, 2, 3].map(() => new THREE.Vector3()) },
};
export const FLARE = /* glsl */ `
uniform vec4 uFlareP[4]; uniform vec3 uFlareC[4];
vec3 flare( vec3 w ) { vec3 s = vec3( 0.0 );
  for ( int i = 0; i < 4; i ++ ) { vec4 f = uFlareP[ i ]; if ( f.w > 0.01 ) { float a = 1.0 - length( w - f.xyz ) / f.w; if ( a > 0.0 ) { a *= a; s += uFlareC[ i ] * ( floor( a * 5.0 + 0.5 ) * 0.12 + a * 0.4 ); } } }
  return s; }`;
/** ผ้าจอหนังย้อนแสงไฟตะเกียง ใช้ร่วมกันทุกวัสดุ */
export const CLOTH = /* glsl */ `
uniform float uTheatre; uniform vec2 uRes;
vec3 cloth() {
  vec2 q = gl_FragCoord.xy / uRes - vec2( 0.5, 0.42 ); q.x *= uRes.x / uRes.y;
  float d = length( q );
  // ตะเกียงหลังจอ: กลางอำพันนุ่ม ขอบแดงมืด ต่ำกว่าเกณฑ์ฟุ้งเพื่อให้เงาคมเต็มตัว
  vec3 c = mix( vec3( 0.98, 0.52, 0.17 ), vec3( 0.66, 0.24, 0.06 ), smoothstep( 0.0, 0.34, d ) ); c = mix( c, vec3( 0.10, 0.018, 0.012 ), smoothstep( 0.28, 0.98, d ) );
  float weave = sin( gl_FragCoord.x * 1.7 ) * sin( gl_FragCoord.y * 1.7 );
  return c * ( 0.95 + 0.05 * weave );
}`;

export function initToon() {
  if (!toonShared.uPierce.value) toonShared.uPierce.value = makePierceTexture(256);
  if (!toonShared.uPool.value) { const t = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); t.needsUpdate = true; toonShared.uPool.value = t; }
}

export interface FxUniforms {
  uFlash: { value: number };
  uShadow: { value: number };
  uDissolve: { value: number };
  uAura: { value: THREE.Color };
  uScale: { value: number };
}

export function fxUniforms(): FxUniforms {
  return {
    uFlash: { value: 0 },
    uShadow: { value: 0 },
    uDissolve: { value: 0 },
    uAura: { value: new THREE.Color(0xffa032) },
    uScale: { value: 1 },
  };
}

const RAMP = /* glsl */ `
uniform vec3 uShadeA; uniform vec3 uShadeB;
vec3 getGradientIrradiance( vec3 normal, vec3 lightDirection ) {
  float l = dot( normal, lightDirection ) * 0.5 + 0.5;
  float w = fwidth( l ) * 0.8 + 0.004;
  float a = smoothstep( 0.52 - w, 0.52 + w, l );
  float b = smoothstep( 0.26 - w, 0.26 + w, l );
  return mix( mix( uShadeB, uShadeA, b ), vec3( 1.0 ), a );
}`;

const FRAG_HEAD = /* glsl */ `
uniform float uTime; uniform vec3 uRim; uniform sampler2D uPierce; uniform float uGlowGain; uniform vec3 uGlossTint;
varying vec3 vRest; varying vec3 vRestN;
${CLOTH}
#ifndef OUTLINE
  ${FLARE}
  varying vec3 vW; uniform sampler2D uPool; uniform vec4 uPoolBox; uniform float uPoolGain;
  /** แสงไฟใกล้ตัว: ตัดเป็นชั้นแบบอนิเมะ จางลงตามความสูง */
  vec3 poolAt( vec3 w ) {
    vec3 c = texture2D( uPool, ( w.xz - uPoolBox.xy ) * uPoolBox.zw ).rgb;
    float l = max( c.r, max( c.g, c.b ) );
    if ( l < 0.004 ) return vec3( 0.0 );
    float s = l * 5.0, k = floor( s ), f = s - k, e = fwidth( s ) * 0.75 + 0.02;
    float b = ( k + smoothstep( 0.5 - e, 0.5 + e, f ) ) / 5.0;
    return c * ( mix( l, b, 0.6 ) / l ) * uPoolGain * exp( -max( w.y - 1.2, 0.0 ) * 0.17 );
  }
#endif
#ifdef FACE
  uniform float uUnlit;
#endif
#ifdef CROWD
  varying vec4 vFx; varying vec3 vAura; varying float vScale; uniform vec4 uSee;
  #define FX_FLASH vFx.x
  #define FX_SHADOW vFx.y
  #define FX_DISSOLVE vFx.z
  #define FX_AURA vAura
  #define FX_SCALE vScale
#else
  uniform float uFlash; uniform float uShadow; uniform float uDissolve; uniform vec3 uAura; uniform float uScale;
  #define FX_FLASH uFlash
  #define FX_SHADOW uShadow
  #define FX_DISSOLVE uDissolve
  #define FX_AURA uAura
  #define FX_SCALE uScale
#endif
float pierce( vec3 p, vec3 n ) {
  vec3 w = abs( n ); w = pow( w, vec3( 5.0 ) ); w /= max( w.x + w.y + w.z, 1e-6 );
  return texture2D( uPierce, p.zy ).r * w.x + texture2D( uPierce, p.xz ).r * w.y + texture2D( uPierce, p.xy ).r * w.z;
}
float hash13( vec3 p ) { p = fract( p * 0.1031 ); p += dot( p, p.zyx + 31.32 ); return fract( ( p.x + p.y ) * p.z ); }
float vnoise( vec3 p ) {
  vec3 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( mix( hash13( i ), hash13( i + vec3(1,0,0) ), f.x ), mix( hash13( i + vec3(0,1,0) ), hash13( i + vec3(1,1,0) ), f.x ), f.y ),
              mix( mix( hash13( i + vec3(0,0,1) ), hash13( i + vec3(1,0,1) ), f.x ), mix( hash13( i + vec3(0,1,1) ), hash13( i + vec3(1,1,1) ), f.x ), f.y ), f.z );
}`;

const FRAG_DISSOLVE = /* glsl */ `
#ifdef SMALL
{ // ของชิ้นเล็กที่มาจ่อหน้ากล้อง โปร่งลงจนเห็นข้างหลัง
  float sk = smoothstep( 3.0, 1.8, 1.0 / gl_FragCoord.w );
  if ( sk > 0.01 ) { vec2 b = floor( mod( gl_FragCoord.xy, 4.0 ) ); float th = fract( ( b.x * 5.0 + b.y * 7.0 + mod( b.x * b.y, 3.0 ) * 3.0 ) / 16.0 + 0.03 ); if ( th < sk * 0.94 ) discard; }
}
#endif
#ifdef CROWD
{ // ตัวที่อยู่ระหว่างกล้องกับเรา หรือชิดกล้องเกินไป เจาะเป็นลายจุดให้มองทะลุ
  float sd = 1.0 / gl_FragCoord.w, sk = smoothstep( 2.3, 1.1, sd );
  if ( uSee.w > 0.0 && sd < uSee.z - 0.7 ) sk = max( sk, smoothstep( 1.0, 0.45, length( ( gl_FragCoord.xy - uSee.xy ) * vec2( 1.0, 0.75 ) ) / uSee.w ) * smoothstep( uSee.z - 0.7, uSee.z - 1.5, sd ) );
  if ( sk > 0.01 ) { vec2 b = floor( mod( gl_FragCoord.xy, 4.0 ) ); float th = fract( ( b.x * 5.0 + b.y * 7.0 + mod( b.x * b.y, 3.0 ) * 3.0 ) / 16.0 + 0.03 ); if ( th < sk * 0.9 ) discard; }
}
#endif
float dz = FX_DISSOLVE; float dzEdge = 0.0;
if ( dz > 0.001 ) {
  float nz = vnoise( vRest * 9.0 / FX_SCALE ) * 0.7 + vnoise( vRest * 23.0 / FX_SCALE ) * 0.3;
  if ( nz < dz * 1.08 ) discard;
  dzEdge = 1.0 - smoothstep( 0.0, 0.1, nz - dz * 1.08 );
}`;

const FRAG_OUT = /* glsl */ `
{
  vec3 Vv = normalize( vViewPosition );
  float ndv = saturate( dot( normal, Vv ) );
  float upN = normal.y * 0.5 + 0.5;
  float rw = fwidth( ndv ) + 0.01;
  // ขอบแสงจากด้านหลังบน: คมและชัดเสมอ ตัวดำจึงไม่จมหายในฉากมืด
  float back = smoothstep( -0.35, 0.55, dot( normal, normalize( vec3( 0.55, 0.62, -0.55 ) ) ) );
  float rim = 1.0 - smoothstep( 0.34 - rw, 0.34 + rw, ndv + ( 1.0 - back ) * 0.30 );
  float glowSlot = 0.0;
  #if defined( USE_MAP ) && !defined( FACE )
    float sid = vMapUv.x * ${SLOTS.toFixed(1)};
    glowSlot = step( ${GLOW0.toFixed(1)}, sid );
    float gloss = step( ${GLOSS0.toFixed(1)}, sid ) * ( 1.0 - glowSlot );
    if ( gloss > 0.5 ) {
      vec3 Rv = reflect( -Vv, normal );
      float band = smoothstep( 0.50, 0.56, Rv.y ) * ( 1.0 - smoothstep( 0.74, 0.80, Rv.y ) );
      float spot = smoothstep( 0.90, 0.93, dot( Rv, normalize( vec3( -0.45, 0.75, 0.48 ) ) ) );
      outgoingLight += ( band * 0.28 + spot * 0.75 ) * ( 0.25 + diffuseColor.rgb ) * uGlossTint;
    }
  #endif
  #ifdef FACE
    outgoingLight = mix( outgoingLight, diffuseColor.rgb * 1.15, uUnlit );
    rim = 0.0;
  #endif
  vec3 pool = poolAt( vW ) + flare( vW );
  outgoingLight += diffuseColor.rgb * pool * ( 0.72 + 0.28 * upN );
  #ifdef STATIC
    // พื้นราบไม่ใช้ขอบแสง ไม่งั้นพื้นไกลออกไปจะเปลี่ยนเป็นอีกโทนสี
    rim *= 0.25 * ( 1.0 - smoothstep( 0.85, 0.97, vRestN.y ) );
    outgoingLight += uRim * rim * 0.9 * diffuseColor.rgb;
  #else
    outgoingLight += uRim * rim * ( 0.34 + 0.9 * diffuseColor.rgb );
  #endif
  // ผิวธรรมดาสว่างสุดแค่ขาวกระดาษ เหลือความจ้าไว้ให้ของเรืองแสงจริง ๆ
  float ml = max( outgoingLight.r, max( outgoingLight.g, outgoingLight.b ) ); if ( ml > 0.72 ) outgoingLight *= ( 0.72 + 0.26 * ( 1.0 - exp( -( ml - 0.72 ) * 2.4 ) ) ) / ml;
  outgoingLight = mix( outgoingLight, diffuseColor.rgb * uGlowGain, glowSlot );
  if ( FX_SHADOW > 0.001 ) {
    // ผืนหนังทึบ + แสงลอดลายฉลุ + ขอบเรืองสีประจำตัวเจ้าของ
    float hole = smoothstep( 0.32, 0.62, pierce( vRest * ( 2.6 / FX_SCALE ), vRestN ) );
    float breath = 0.82 + 0.18 * sin( uTime * 2.4 + vRest.y * 3.0 / FX_SCALE );
    float lum = dot( outgoingLight, vec3( 0.3, 0.5, 0.2 ) );
    vec3 hide = vec3( 0.030, 0.022, 0.030 ) + FX_AURA * 0.05 * lum;
    float fres = pow( 1.0 - ndv, 2.2 );
    vec3 sh = mix( hide, FX_AURA * 1.0 * breath, hole * 0.92 );
    sh += FX_AURA * fres * 0.68;
    sh = mix( sh, FX_AURA * 1.7, glowSlot );
    outgoingLight = mix( outgoingLight, sh, FX_SHADOW );
  }
  outgoingLight = mix( outgoingLight, vec3( 1.25, 1.18, 1.1 ), FX_FLASH );
  outgoingLight = mix( outgoingLight, FX_AURA * 2.0, dzEdge );
  if ( uTheatre > 0.001 ) {
    #ifdef STATIC
      vec3 th = cloth();
    #else
      float hl = smoothstep( 0.35, 0.6, pierce( vRest * ( 2.6 / FX_SCALE ), vRestN ) );
      vec3 th = mix( vec3( 0.008, 0.003, 0.005 ), cloth() * 0.9, hl * 0.75 );
      th = mix( th, cloth() * 1.25, glowSlot * 0.8 );
    #endif
    outgoingLight = mix( outgoingLight, th, uTheatre );
  }
}
#include <opaque_fragment>`;
const FRAG_FOG = /* glsl */ `
#ifdef USE_FOG
  #ifdef FOG_EXP2
    float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
  #else
    float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
  #endif
  gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor * ( 1.0 - uTheatre ) );
#endif`;

export interface ToonOpts {
  map?: THREE.Texture | null;
  vertexColors?: boolean;
  fx?: FxUniforms;
  crowd?: { tex: { value: THREE.Texture | null }; bones: number };
  side?: THREE.Side;
  transparent?: boolean;
  /** แผ่นหน้า: ไม่มีช่องสี และสว่างกว่าแสงจริงเล็กน้อยให้ตาอ่านออกในที่มืด */ face?: boolean;
  /** ของนิ่งในฉาก  rows = เปลี่ยนแถวพาเลตรายชิ้นด้วย attribute iRow  small = ชิ้นเล็ก โปร่งลงเมื่อชิดกล้อง */ fixed?: boolean; rows?: boolean; small?: boolean;
}

/** ส่วนแก้ vertex shader สำหรับฝูง: อ่านเมทริกซ์กระดูกจากเท็กซ์เจอร์ตามเฟรมของแต่ละตัว */
export const CROWD_PARS = /* glsl */ `
uniform highp sampler2D uBones; uniform float uBoneCount;
attribute vec4 iAnim; attribute vec4 iFx; attribute vec4 iAura;
attribute vec4 skinIndex; attribute vec4 skinWeight;
mat4 crowdBone( float b, float row ) {
  int x = int( b + 0.5 ) * 3; int y = int( row + 0.5 );
  vec4 a = texelFetch( uBones, ivec2( x, y ), 0 ), c = texelFetch( uBones, ivec2( x + 1, y ), 0 ), d = texelFetch( uBones, ivec2( x + 2, y ), 0 );
  return mat4( a.x, c.x, d.x, 0.0, a.y, c.y, d.y, 0.0, a.z, c.z, d.z, 0.0, a.w, c.w, d.w, 1.0 );
}
mat4 crowdSkin( float row ) {
  mat4 m = crowdBone( skinIndex.x, row ) * skinWeight.x;
  if ( skinWeight.y > 0.0 ) m += crowdBone( skinIndex.y, row ) * skinWeight.y;
  if ( skinWeight.z > 0.0 ) m += crowdBone( skinIndex.z, row ) * skinWeight.z;
  if ( skinWeight.w > 0.0 ) m += crowdBone( skinIndex.w, row ) * skinWeight.w;
  return m;
}
mat4 crowdMatrix() {
  mat4 m = crowdSkin( iAnim.x );
  if ( iAnim.z > 0.001 ) m = m * ( 1.0 - iAnim.z ) + crowdSkin( iAnim.y ) * iAnim.z;
  return m;
}`;

export function toonMaterial(o: ToonOpts = {}): THREE.MeshToonMaterial {
  initToon();
  const m = new THREE.MeshToonMaterial({ map: o.map ?? null, vertexColors: o.vertexColors ?? true, side: o.side ?? THREE.FrontSide, transparent: o.transparent ?? false });
  const fx = o.fx ?? fxUniforms();
  m.userData.fx = fx;
  const crowd = o.crowd;
  const unlit = { value: 0.3 };
  m.userData.unlit = unlit;
  if (crowd) m.defines = { ...(m.defines ?? {}), CROWD: '' };
  if (o.face) m.defines = { ...(m.defines ?? {}), FACE: '' };
  if (o.fixed) m.defines = { ...(m.defines ?? {}), STATIC: '' };
  if (o.small) m.defines = { ...(m.defines ?? {}), SMALL: '' };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, toonShared, fx);
    if (o.face) s.uniforms.uUnlit = unlit;
    if (crowd) {
      s.uniforms.uBones = crowd.tex;
      s.uniforms.uBoneCount = { value: crowd.bones };
    }
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vRest; varying vec3 vRestN; varying vec3 vW;\n${o.rows ? 'attribute float iRow;' : ''}${crowd ? `${CROWD_PARS}\nvarying vec4 vFx; varying vec3 vAura; varying float vScale;` : ''}`)
      .replace('#include <uv_vertex>', `#include <uv_vertex>${o.rows ? '\nvMapUv.y += iRow;' : ''}`)
      .replace('#include <project_vertex>', `#include <project_vertex>
        vec4 wP = vec4( transformed, 1.0 );
        #ifdef USE_INSTANCING
          wP = instanceMatrix * wP;
        #endif
        vW = ( modelMatrix * wP ).xyz;`)
      .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\nvRestN = objectNormal;${crowd ? '\nmat4 cm = crowdMatrix(); objectNormal = mat3( cm ) * objectNormal; vFx = iFx; vAura = iAura.rgb; vScale = iAura.a;' : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvRest = position;${crowd ? '\ntransformed = ( cm * vec4( transformed, 1.0 ) ).xyz;' : ''}`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAG_HEAD}`)
      .replace('#include <gradientmap_pars_fragment>', RAMP)
      .replace('#include <map_fragment>', `${FRAG_DISSOLVE}\n#include <map_fragment>`)
      .replace('#include <opaque_fragment>', FRAG_OUT)
      .replace('#include <fog_fragment>', FRAG_FOG);
  };
  m.customProgramCacheKey = () => `toon${crowd ? 'C' : ''}${o.face ? 'F' : ''}${o.fixed ? 'S' : ''}${o.rows ? 'R' : ''}${o.small ? 'N' : ''}`;
  return m;
}

export const outlineShared = { uWidth: { value: 0.0022 } };

/** เส้นขอบ: ขยายผิวออกตามเส้นตั้งฉากแล้ววาดด้านหลัง ความหนาคงที่บนจอ */
export function outlineMaterial(o: { crowd?: ToonOpts['crowd']; fx?: FxUniforms; color?: number } = {}): THREE.MeshBasicMaterial {
  const m = new THREE.MeshBasicMaterial({ color: o.color ?? 0x140c1c, side: THREE.BackSide });
  const fx = o.fx ?? fxUniforms();
  const crowd = o.crowd;
  m.defines = { ...(m.defines ?? {}), OUTLINE: '', ...(crowd ? { CROWD: '' } : {}) };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, fx, { uTheatre: toonShared.uTheatre, uSee: toonShared.uSee, uRes: toonShared.uRes, uWidth: outlineShared.uWidth, uTime: toonShared.uTime, uRim: toonShared.uRim, uPierce: toonShared.uPierce, uGlowGain: toonShared.uGlowGain, uGlossTint: toonShared.uGlossTint });
    if (crowd) {
      s.uniforms.uBones = crowd.tex;
      s.uniforms.uBoneCount = { value: crowd.bones };
    }
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nattribute vec3 aSmooth; uniform float uWidth; varying vec3 vRest; varying vec3 vRestN;\n${crowd ? `${CROWD_PARS}\nvarying vec4 vFx; varying vec3 vAura; varying float vScale;` : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvRest = position; vRestN = aSmooth;\n${crowd ? 'mat4 cm = crowdMatrix(); transformed = ( cm * vec4( transformed, 1.0 ) ).xyz; vFx = iFx; vAura = iAura.rgb; vScale = iAura.a;' : ''}`)
      .replace('#include <project_vertex>', `
        vec3 oN = aSmooth;
        ${crowd ? 'oN = mat3( cm ) * oN; oN = mat3( instanceMatrix ) * oN;' : '#ifdef USE_SKINNING\n mat4 sm = skinWeight.x * boneMatX + skinWeight.y * boneMatY + skinWeight.z * boneMatZ + skinWeight.w * boneMatW; oN = ( bindMatrixInverse * sm * bindMatrix * vec4( oN, 0.0 ) ).xyz;\n #endif'}
        #include <project_vertex>
        vec3 vN = normalize( ( modelViewMatrix * vec4( oN, 0.0 ) ).xyz );
        float oz = clamp( -mvPosition.z, 1.0, 26.0 );
        mvPosition.xyz += vN * uWidth * oz;
        gl_Position = projectionMatrix * mvPosition;`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAG_HEAD}`)
      .replace('#include <map_fragment>', `${FRAG_DISSOLVE}\n#include <map_fragment>`)
      .replace('#include <opaque_fragment>', `outgoingLight = mix( outgoingLight, FX_AURA * 0.8, FX_SHADOW * 0.85 ); outgoingLight = mix( outgoingLight, FX_AURA * 1.6, dzEdge ); outgoingLight = mix( outgoingLight, vec3( 0.01, 0.005, 0.006 ), uTheatre );\n#include <opaque_fragment>`)
      .replace('#include <fog_fragment>', FRAG_FOG);
    if (!crowd) {
      s.vertexShader = s.vertexShader.replace('#if defined ( USE_ENVMAP ) || defined ( USE_SKINNING )', '#if 1');
    }
  };
  m.customProgramCacheKey = () => `outline${crowd ? 'C' : ''}`;
  return m;
}

/** เฉลี่ย normal ของจุดที่ซ้อนกัน เพื่อให้เส้นขอบไม่แตกตามมุมแข็ง */
export function addSmoothNormals(g: THREE.BufferGeometry) {
  if (g.getAttribute('aSmooth')) return g;
  const p = g.getAttribute('position');
  const n = g.getAttribute('normal');
  const acc = new Map<string, [number, number, number]>();
  const keys: string[] = new Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const k = `${Math.round(p.getX(i) * 2000)},${Math.round(p.getY(i) * 2000)},${Math.round(p.getZ(i) * 2000)}`;
    keys[i] = k;
    const a = acc.get(k);
    if (a) {
      a[0] += n.getX(i);
      a[1] += n.getY(i);
      a[2] += n.getZ(i);
    } else acc.set(k, [n.getX(i), n.getY(i), n.getZ(i)]);
  }
  const out = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const a = acc.get(keys[i]!)!;
    const l = Math.hypot(a[0], a[1], a[2]) || 1;
    out[i * 3] = a[0] / l;
    out[i * 3 + 1] = a[1] / l;
    out[i * 3 + 2] = a[2] / l;
  }
  g.setAttribute('aSmooth', new THREE.BufferAttribute(out, 3));
  return g;
}
