/** พื้นเมือง แม่น้ำ ตลิ่ง เส้นถนน และเงาสะท้อนนีออนบนพื้นเปียก วาดด้วยสูตรจากแผนที่ระยะ (ไม่ใช้ภาพพื้นผิว) */
import * as THREE from 'three';
import { BRIDGE, CANAL, type City, LAKE, nearLine, PIERS, PLAZAS, type Pt, RIVER, ROADS, waterDist } from '../../shared/city.ts';
import { ENV_GLSL, env } from './env.ts';

const SIZE = 400, HALF = SIZE / 2;
export const ZONE_BOX = new THREE.Vector4(-HALF, -HALF, 1 / SIZE, 1 / SIZE);

/** แปลงระยะเป็น 0..255 */
const enc = (d: number, lo: number, span: number) => Math.max(0, Math.min(255, Math.round(((d + lo) / span) * 255)));

export interface ZoneMaps { a: THREE.DataTexture; b: THREE.DataTexture }
/** แผนที่ระยะสองแผ่น: a = ถนน น้ำ ทางเดินสวน ลานหิน  b = หญ้า ตลาด เงาตึก ทางเท้า */
export function zoneMaps(city: City, N = 1024): ZoneMaps {
  const S = SIZE / N, A = new Uint8Array(N * N * 4).fill(255), B = new Uint8Array(N * N * 4).fill(255);
  const band = (arr: Uint8Array, ch: number, x0: number, y0: number, x1: number, y1: number, half: number, lo: number, span: number) => {
    const m = half + span - lo + 0.5, ux = x1 - x0, uy = y1 - y0, L = ux * ux + uy * uy || 1;
    const i0 = Math.max(0, Math.floor((Math.min(x0, x1) - m + HALF) / S)), i1 = Math.min(N - 1, Math.ceil((Math.max(x0, x1) + m + HALF) / S));
    const j0 = Math.max(0, Math.floor((-Math.max(y0, y1) - m + HALF) / S)), j1 = Math.min(N - 1, Math.ceil((-Math.min(y0, y1) + m + HALF) / S));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = -HALF + (i + 0.5) * S, y = HALF - (j + 0.5) * S;
      let t = ((x - x0) * ux + (y - y0) * uy) / L; t = t < 0 ? 0 : t > 1 ? 1 : t;
      const v = enc(Math.hypot(x - x0 - ux * t, y - y0 - uy * t) - half, lo, span), k = (j * N + i) * 4 + ch;
      if (v < arr[k]!) arr[k] = v;
    }
  };
  const line = (arr: Uint8Array, ch: number, p: readonly Pt[], half: number, lo: number, span: number) => { for (let i = 0; i < p.length - 1; i++) band(arr, ch, p[i]![0], p[i]![1], p[i + 1]![0], p[i + 1]![1], half, lo, span); };
  for (const r of ROADS) if (r.kind === 'path') line(A, 2, r.pts, r.half, 2, 10); else { line(A, 0, r.pts, r.half, 2, 10); line(B, 3, r.pts, r.half + r.walk, 2, 10); }
  line(A, 1, RIVER.pts, RIVER.half, 4, 12); line(A, 1, CANAL.pts, CANAL.half, 4, 12);
  band(A, 1, LAKE.x, LAKE.y, LAKE.x, LAKE.y, LAKE.r, 4, 12);
  for (const p of PLAZAS) band(p.kind === 'stone' ? A : B, p.kind === 'stone' ? 3 : p.kind === 'grass' ? 0 : 1, p.x, p.y, p.x, p.y, p.r, 2, 10);
  // ฝั่งธนทั้งฝั่งเป็นสวน
  for (let j = 0; j < N; j++) {
    const y = HALF - (j + 0.5) * S, P = RIVER.pts;
    let rx = P[0]![0];
    for (let k = 0; k < P.length - 1; k++) if (P[k]![1] >= y && P[k + 1]![1] < y) { const t = (P[k]![1] - y) / (P[k]![1] - P[k + 1]![1]); rx = P[k]![0] + (P[k + 1]![0] - P[k]![0]) * t; break; }
    const n = Math.min(N, Math.floor((rx + HALF) / S));
    for (let i = 0; i < n; i++) B[(j * N + i) * 4] = 0;
  }
  // เงาตึกจากแสงจันทร์ + เงาชิดผนัง
  const c = document.createElement('canvas'); c.width = c.height = N;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.fillStyle = '#fff'; g.fillRect(0, 0, N, N);
  const K = 1 / S, sx = 0.52, sz = -0.72;
  const solids = city.col.solids.filter((s) => (s.h ?? 0) > 1.2 || s.hx !== undefined);
  g.fillStyle = 'rgba(0,0,0,1)';
  const corners = (s: (typeof solids)[number], e: number) => {
    const o: Pt[] = [], cs = Math.cos(s.yaw ?? 0), sn = Math.sin(s.yaw ?? 0);
    if (s.hx !== undefined) for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) { const lx = a * (s.hx + e), lz = b * (s.hz! + e); o.push([s.x + lx * cs + lz * sn, s.z - lx * sn + lz * cs]); }
    else for (let k = 0; k < 10; k++) { const t = (k / 10) * Math.PI * 2; o.push([s.x + Math.cos(t) * (s.r + e), s.z + Math.sin(t) * (s.r + e)]); }
    return o;
  };
  const fill = (p: Pt[]) => { g.beginPath(); p.forEach(([x, z], i) => { const u = (x + HALF) * K, v = (z + HALF) * K; if (i) g.lineTo(u, v); else g.moveTo(u, v); }); g.closePath(); g.fill(); };
  g.fillStyle = '#9a9a9a';
  for (const s of solids) {
    const h = Math.min(26, s.h ?? 0); if (h < 2.4) continue;
    const q = corners(s, 0); fill(hull([...q, ...q.map(([x, z]): Pt => [x + h * sx, z + h * sz])]));
  }
  for (const [e, al] of [[3.2, 0.1], [2.1, 0.12], [1.2, 0.15], [0.5, 0.2]] as const) { g.fillStyle = `rgba(0,0,0,${al})`; for (const s of solids) if (s.hx !== undefined || s.r > 0.6) fill(corners(s, e)); }
  const px = g.getImageData(0, 0, N, N).data;
  for (let i = 0; i < N * N; i++) B[i * 4 + 2] = px[i * 4]!;
  const mk = (d: Uint8Array) => { const t = new THREE.DataTexture(d as Uint8Array<ArrayBuffer>, N, N); t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true; return t; };
  return { a: mk(A), b: mk(B) };
}
/** เปลือกนอกของชุดจุด */
function hull(p: Pt[]): Pt[] {
  const s = p.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), x = (o: Pt, a: Pt, b: Pt) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo: Pt[] = [], up: Pt[] = [];
  for (const q of s) { while (lo.length > 1 && x(lo[lo.length - 2]!, lo[lo.length - 1]!, q) <= 0) lo.pop(); lo.push(q); }
  for (const q of s.reverse()) { while (up.length > 1 && x(up[up.length - 2]!, up[up.length - 1]!, q) <= 0) up.pop(); up.push(q); }
  return [...lo.slice(0, -1), ...up.slice(0, -1)];
}

const VERT = /* glsl */ `varying vec3 vW; varying float vZ; void main() { vec4 w = modelMatrix * vec4( position, 1.0 ); vW = w.xyz; vec4 mv = viewMatrix * w; vZ = -mv.z; gl_Position = projectionMatrix * mv; }`;

/** ความเปียกของพื้น + ท้องฟ้าที่สะท้อนในแอ่งน้ำ (ใช้ร่วมกันระหว่างพื้นกับเงาสะท้อนไฟ) */
const WET = /* glsl */ `
uniform sampler2D uZ0; uniform sampler2D uZ1; uniform vec4 uBox; uniform float uWet;
float puddle( vec2 p ) { return smoothstep( 0.50, 0.56, fbm( p * 0.16 + 11.0 ) + 0.10 * n21( p * 0.9 ) ); }
#ifdef CITY
float wetAt( vec2 p ) {
  vec2 uv = ( p - uBox.xy ) * uBox.zw; vec4 a = texture2D( uZ0, uv ), b = texture2D( uZ1, uv );
  float w = a.g * 12.0 - 4.0; if ( w < 0.0 ) return 1.0;
  float hard = max( smoothstep( 0.3, -0.3, b.a * 10.0 - 2.0 ), smoothstep( 0.4, -0.4, a.a * 10.0 - 2.0 ) * 0.8 );
  float rd = smoothstep( 0.2, -0.4, a.r * 10.0 - 2.0 );
  return ( max( puddle( p ), 0.24 * rd ) * max( hard, rd ) + 0.05 ) * uWet;
}
#else
float wetAt( vec2 p ) { return ( puddle( p ) * 0.9 + 0.12 ) * uWet; }
#endif
uniform vec3 uSkyTop; uniform vec3 uSkyLow;
vec3 skyRef( vec3 d ) {
  vec3 c = mix( uSkyLow, uSkyTop, smoothstep( 0.0, 0.7, d.y ) );
  #if defined( CITY ) || defined( DUEL )
    float s = atan( d.x, d.z ) * 0.62 + 0.25, v = asin( clamp( d.y, -1.0, 1.0 ) );
    float e = abs( v - 0.62 - s * 0.42 ); c += vec3( 0.52, 0.24, 1.0 ) * ( 1.3 * exp( -e * 26.0 ) + 0.26 * exp( -e * 5.0 ) ) * smoothstep( 1.05, 0.35, abs( s - 0.05 ) );
  #endif
  return c;
}`;

const GROUND = /* glsl */ `
varying vec3 vW; varying float vZ;
${ENV_GLSL}
${WET}
vec2 tile( vec2 p, float s, float g ) {
  vec2 q = p / s, i = floor( q ), f = fract( q ), w = fwidth( q ), e = vec2( g / s ), m = min( f, 1.0 - f );
  vec2 l = smoothstep( e + w, e - w * 0.5, m );
  return vec2( h21( i ), max( l.x, l.y ) * ( 1.0 - smoothstep( 0.18, 0.5, max( w.x, w.y ) ) ) );
}
float inside( float d ) { float w = fwidth( d ) * 0.8 + 0.01; return smoothstep( w, -w, d ); }
void main() {
  vec2 p = vW.xz; float blot = smoothstep( 0.47, 0.53, fbm( p * 0.13 ) ), fine = n21( p * 2.3 );
  vec3 c; float shade = 1.0;
  #ifdef CITY
    vec2 uv = ( p - uBox.xy ) * uBox.zw; vec4 a = texture2D( uZ0, uv ), b = texture2D( uZ1, uv );
    float road = a.r * 10.0 - 2.0, water = a.g * 12.0 - 4.0, path = a.b * 10.0 - 2.0, stone = a.a * 10.0 - 2.0, grass = b.r * 10.0 - 2.0, market = b.g * 10.0 - 2.0, walk = b.a * 10.0 - 2.0;
    if ( water < 0.0 ) discard;
    shade = mix( 0.30, 1.0, b.b );
    // ลานปูนเก่าระหว่างตึก
    vec2 T = tile( p, 3.4, 0.035 );
    c = mix( vec3( 0.062, 0.058, 0.066 ), vec3( 0.088, 0.080, 0.084 ), blot ) * ( 0.88 + 0.24 * T.x ); c *= 1.0 - 0.45 * T.y;
    // หญ้า: สองเฉดตัดคม มีกอเข้ม
    float gm = max( inside( grass + ( fine - 0.5 ) * 0.7 ), smoothstep( 0.0, -0.01, grass + 1.9 ) );
    float gb = smoothstep( 0.49, 0.52, fbm( p * 0.42 ) ), gt = smoothstep( 0.60, 0.63, n21( p * 3.1 ) * 0.6 + n21( p * 7.0 ) * 0.4 );
    vec3 gc = mix( vec3( 0.026, 0.058, 0.036 ), vec3( 0.040, 0.086, 0.046 ), gb ); gc = mix( gc, vec3( 0.062, 0.120, 0.058 ), gt * 0.7 );
    c = mix( c, gc, gm );
    // ทางเดินสวน: อิฐสลับ
    float pm = inside( path + ( fine - 0.5 ) * 0.35 ); vec2 bp = p / vec2( 0.62, 0.31 ); bp.x += 0.5 * mod( floor( bp.y ), 2.0 ); vec2 B = tile( bp, 1.0, 0.05 );
    c = mix( c, mix( vec3( 0.094, 0.062, 0.050 ), vec3( 0.130, 0.088, 0.066 ), B.x ) * ( 1.0 - 0.5 * B.y ) * ( 0.85 + 0.3 * blot ), pm );
    // ลานตลาด
    float mm = inside( market ); vec2 Mt = tile( p, 2.2, 0.03 ); c = mix( c, mix( vec3( 0.084, 0.070, 0.066 ), vec3( 0.108, 0.090, 0.080 ), blot ) * ( 0.9 + 0.2 * Mt.x ) * ( 1.0 - 0.35 * Mt.y ), mm );
    // ทางเท้า: กระเบื้องลอนกรุงเทพ
    float wm = inside( walk ); vec2 W1 = tile( p, 0.6, 0.012 ); vec2 wq = fract( p / 0.6 ) - 0.5; float wave = smoothstep( 0.05, 0.02, abs( length( wq ) - 0.28 ) ) * ( 1.0 - smoothstep( 0.02, 0.09, fwidth( p.x ) ) );
    c = mix( c, mix( vec3( 0.120, 0.098, 0.094 ), vec3( 0.150, 0.126, 0.112 ), step( 0.55, W1.x ) ) * ( 1.0 - 0.4 * W1.y - 0.18 * wave ), wm );
    // ลานหิน: แผ่นใหญ่ทแยง
    float sm = inside( stone ); vec2 dp = vec2( p.x + p.y, p.x - p.y ) * 0.70711; vec2 S1 = tile( dp, 1.5, 0.022 );
    vec3 sc = mix( vec3( 0.084, 0.074, 0.086 ), vec3( 0.118, 0.102, 0.102 ), S1.x * 0.7 + 0.3 * blot ) * ( 1.0 - 0.45 * S1.y );
    float ringL = smoothstep( 0.16, 0.10, abs( stone + 0.55 ) ); sc = mix( sc, vec3( 0.24, 0.17, 0.085 ), ringL * 0.8 );
    c = mix( c, sc, sm );
    // ผิวถนน + ขอบปูน
    float rm = inside( road ) * ( 1.0 - sm ); float ck = smoothstep( 0.012, 0.0, abs( fbm( p * 0.6 + 3.0 ) - 0.5 ) ) * 0.4;
    vec3 rc = mix( vec3( 0.034, 0.036, 0.048 ), vec3( 0.044, 0.046, 0.060 ), blot ) * ( 0.94 + 0.12 * fine ) * ( 1.0 - ck );
    c = mix( c, rc, rm );
    float kerb = smoothstep( 0.05, 0.0, abs( road - 0.13 ) - 0.12 ) * wm * ( 1.0 - sm ); c = mix( c, vec3( 0.26, 0.23, 0.21 ), kerb );
    // ขอบตลิ่ง
    c = mix( vec3( 0.12, 0.108, 0.104 ), c, smoothstep( 0.9, 1.0, water ) );
  #else
    // ลานประลองกลางความมืด: วงหินซ้อน ลายกลีบ เส้นทองขอบสนาม
    float r = length( p ), an = atan( p.x, p.y ), W0 = fwidth( r );
    vec2 S1 = tile( p, 1.6, 0.025 ); c = mix( vec3( 0.082, 0.070, 0.082 ), vec3( 0.112, 0.094, 0.098 ), S1.x * 0.7 + 0.3 * blot ) * ( 1.0 - 0.45 * S1.y );
    float seg = r < 8.0 ? 12.0 : r < 14.5 ? 24.0 : 36.0, k = fract( an / 6.28318 * seg ) - 0.5, rr = r < 8.0 ? r : r < 14.5 ? r - 8.0 : r - 14.5;
    float pet = smoothstep( 0.02, -0.02, abs( k ) * 2.0 - sqrt( max( 0.0, 1.0 - rr / 6.5 ) ) ); c *= 0.8 + 0.42 * pet;
    c *= 1.0 - 0.6 * smoothstep( 0.09 + W0, 0.05, abs( rr ) ) * step( 1.0, r );
    float rim = smoothstep( 0.20 + W0, 0.16, abs( r - uRing ) ); c = mix( c, vec3( 0.0 ), smoothstep( uRing, uRing + 0.3, r ) * 0.55 );
    shade = mix( 1.0, 0.45, smoothstep( uRing + 2.0, uRing + 22.0, r ) );
  #endif
  vec3 V = normalize( vW - cameraPosition ), R = vec3( V.x, -V.y, V.z );
  float wet = wetAt( p );
  #ifdef CITY
    wet *= 1.0 - max( gm * ( 1.0 - max( max( pm, sm ), max( wm, rm ) ) ), kerb );
  #endif
  vec3 lit = c * ( 1.0 - 0.45 * wet ) * ( uFlat * shade + poolBand( p ) );
  float fr = 0.16 + 0.84 * pow( 1.0 - clamp( -V.y, 0.0, 1.0 ), 3.0 );
  lit += skyRef( R ) * wet * fr * 0.62;
  #ifdef DUEL
    lit += vec3( 1.5, 0.72, 0.22 ) * rim * ( 0.8 + 0.2 * sin( uTime * 2.0 + an * 6.0 ) );
  #endif
  gl_FragColor = vec4( finish( lit, vZ ), 1.0 );
}`;

const black = () => { const t = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); t.needsUpdate = true; return t; };
function mat(frag: string, defs: Record<string, string>, z: ZoneMaps | null, wet: number, extra: Record<string, THREE.IUniform> = {}, vert = VERT) {
  const e = black();
  return new THREE.ShaderMaterial({ vertexShader: vert, fragmentShader: frag, defines: defs, toneMapped: false, fog: false, uniforms: { ...env, uZ0: { value: z?.a ?? e }, uZ1: { value: z?.b ?? e }, uBox: { value: ZONE_BOX }, uWet: { value: wet }, ...extra } });
}

export function cityGround(z: ZoneMaps): THREE.Mesh {
  const g = new THREE.PlaneGeometry(1100, 1100); g.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(g, mat(GROUND, { CITY: '' }, z, 1));
  m.frustumCulled = false; m.renderOrder = -2;
  return m;
}
export function duelGround(ring: number): THREE.Mesh {
  const g = new THREE.CircleGeometry(150, 64); g.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(g, mat(GROUND.replace('varying vec3 vW;', 'uniform float uRing; varying vec3 vW;'), { DUEL: '' }, null, 0.75, { uRing: { value: ring } }));
  m.frustumCulled = false; m.renderOrder = -2;
  return m;
}

/** ผิวน้ำ: มืดลึก ริ้วแสงตัดคม สะท้อนรอยแยกบนฟ้า */
export function cityWater(z: ZoneMaps): THREE.Mesh {
  const g = new THREE.PlaneGeometry(1100, 1100); g.rotateX(-Math.PI / 2); g.translate(0, -0.8, 0);
  const frag = /* glsl */ `varying vec3 vW; varying float vZ;
${ENV_GLSL}
${WET}
void main() {
  vec2 p = vW.xz, uv = ( p - uBox.xy ) * uBox.zw; float d = texture2D( uZ0, uv ).g * 12.0 - 4.0;
  vec2 q = p * vec2( 0.34, 0.34 ); float t = uTime * 0.16;
  float n = fbm( q + vec2( t, -t * 0.7 ) ), m = fbm( q * 1.7 - vec2( t * 0.9, t * 0.5 ) + n );
  vec3 V = normalize( vW - cameraPosition ), R = normalize( vec3( V.x + ( n - 0.5 ) * 0.5, -V.y, V.z + ( m - 0.5 ) * 0.5 ) );
  float fr = 0.12 + 0.88 * pow( 1.0 - clamp( -V.y, 0.0, 1.0 ), 3.0 );
  vec3 c = mix( vec3( 0.006, 0.018, 0.030 ), vec3( 0.012, 0.040, 0.050 ), smoothstep( -4.0, 0.0, d ) );
  c += skyRef( R ) * fr * 0.9;
  float rip = smoothstep( 0.020, 0.0, abs( m - 0.5 ) ) * smoothstep( 0.44, 0.60, n ) * smoothstep( 80.0, 16.0, vZ ); c += rip * vec3( 0.08, 0.11, 0.20 );
  float foam = smoothstep( 0.55, 0.62, sin( d * 3.4 + uTime * 1.1 + n * 7.0 ) * 0.5 + 0.5 ) * smoothstep( -1.7, -0.2, d ) * smoothstep( 0.45, 0.6, m + 0.1 ); c += foam * vec3( 0.13, 0.15, 0.20 );
  c += poolRaw( p ) * uPoolGain * ( 0.10 + 0.55 * rip );
  gl_FragColor = vec4( finish( c, vZ ), 1.0 );
}`;
  const w = new THREE.Mesh(g, mat(frag, { CITY: '' }, z, 1));
  w.frustumCulled = false; w.renderOrder = -1;
  return w;
}

/** วัสดุเรียบรับแสงไฟพื้น ใช้กับตลิ่งและเส้นถนน (สีต่อจุด) */
const PAINT = /* glsl */ `varying vec3 vW; varying float vZ; varying vec3 vC; varying float vL;
${ENV_GLSL}
void main() { vec3 c = vC * ( uFlat * vL + poolRaw( vW.xz ) * uPoolGain * 0.9 ); gl_FragColor = vec4( finish( c, vZ ), 1.0 ); }`;
const PAINT_V = /* glsl */ `attribute vec3 color; varying vec3 vC; varying float vL; varying vec3 vW; varying float vZ; void main() { vC = color; vec4 w = modelMatrix * vec4( position, 1.0 ); vW = w.xyz; vL = 0.30 + 0.70 * clamp( dot( normal, normalize( vec3( -1.6, 2.6, 2.2 ) ) ) * 1.3, 0.0, 1.0 ); vec4 mv = viewMatrix * w; vZ = -mv.z; gl_Position = projectionMatrix * mv; }`;

/** ตลิ่งคอนกรีตมีสันกั้น และเส้นประ ทางม้าลายบนถนน */
export function cityEdges(): THREE.Group {
  const G = new THREE.Group();
  const pos: number[] = [], nor: number[] = [], col: number[] = [], idx: number[] = [];
  const quad = (a: number[], b: number[], c: number[], d: number[], n: number[], k: number[]) => { const i = pos.length / 3; for (const v of [a, b, c, d]) { pos.push(...v); nor.push(...n); col.push(...k); } idx.push(i, i + 1, i + 2, i, i + 2, i + 3); };
  const mouth = (x: number, y: number) => Math.abs(y - BRIDGE.y) < BRIDGE.w + 0.6 && Math.abs(x - BRIDGE.x) > BRIDGE.half - 3;
  const pier = (x: number, y: number) => PIERS.some((q) => { const dx = x - q.x, dy = y - q.y, c = Math.cos(q.yaw), s = Math.sin(q.yaw); return Math.abs(dx * c + dy * s) < q.hx - 0.3 && Math.abs(-dx * s + dy * c) < q.hy + 0.4; });
  const edge = (p: Pt[], side: 1 | -1, half: number, other: { pts: Pt[]; half: number } | null) => {
    const o = p.map(([x, y], i): [number, number, number, number] => { const a = p[Math.max(0, i - 1)]!, b = p[Math.min(p.length - 1, i + 1)]!, L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = (-(b[1] - a[1]) / L) * side, ny = ((b[0] - a[0]) / L) * side; return [x + nx * half, y + ny * half, nx, ny]; });
    for (let i = 0; i < o.length - 1; i++) {
      const L = Math.hypot(o[i + 1]![0] - o[i]![0], o[i + 1]![1] - o[i]![1]), n = Math.max(1, Math.round(L / 2));
      for (let k = 0; k < n; k++) {
        const at = (t: number) => o[i]!.map((v, q) => v + (o[i + 1]![q]! - v) * t);
        const A = at(k / n), B = at((k + 1) / n), mx = (A[0]! + B[0]!) / 2, my = (A[1]! + B[1]!) / 2;
        if (other && nearLine(other.pts, mx, my).d < other.half) continue;
        const cap = !pier(mx, my) && !mouth(mx, my), h = cap ? 0.34 : 0.01, w = 0.42;
        const v = (P: number[], off: number, y: number) => [P[0]! + P[2]! * off, y, -(P[1]! + P[3]! * off)];
        const N = [A[2]!, 0, -A[3]!], I = [-A[2]!, 0, A[3]!], f = side > 0;
        const q = (a: number[], b: number[], c: number[], d: number[], nn: number[], kk: number[]) => (f ? quad(a, b, c, d, nn, kk) : quad(b, a, d, c, nn, kk));
        q(v(B, 0, -2), v(A, 0, -2), v(A, 0, h), v(B, 0, h), I, [0.105, 0.095, 0.1]);
        q(v(B, 0, h), v(A, 0, h), v(A, w, h), v(B, w, h), [0, 1, 0], k % 4 === 0 ? [0.3, 0.2, 0.09] : [0.2, 0.18, 0.17]);
        if (cap) q(v(B, w, h), v(A, w, h), v(A, w, 0), v(B, w, 0), N, [0.12, 0.105, 0.1]);
      }
    }
  };
  edge(RIVER.pts, 1, RIVER.half, CANAL); edge(RIVER.pts, -1, RIVER.half, CANAL);
  edge(CANAL.pts, 1, CANAL.half, RIVER); edge(CANAL.pts, -1, CANAL.half, RIVER);
  const lake: Pt[] = []; for (let k = 0; k <= 48; k++) { const t = (k / 48) * Math.PI * 2; lake.push([LAKE.x + Math.cos(t) * 0.001, LAKE.y + Math.sin(t) * 0.001]); }
  for (let k = 0; k < 48; k++) {
    const t0 = (k / 48) * Math.PI * 2, t1 = ((k + 1) / 48) * Math.PI * 2, v = (t: number, r: number, y: number) => [LAKE.x + Math.cos(t) * r, y, -(LAKE.y + Math.sin(t) * r)], m = (t0 + t1) / 2, h = 0.34, R = LAKE.r;
    quad(v(t1, R, -2), v(t0, R, -2), v(t0, R, h), v(t1, R, h), [-Math.cos(m), 0, Math.sin(m)], [0.105, 0.095, 0.1]);
    quad(v(t1, R, h), v(t0, R, h), v(t0, R + 0.42, h), v(t1, R + 0.42, h), [0, 1, 0], k % 4 === 0 ? [0.3, 0.2, 0.09] : [0.2, 0.18, 0.17]);
    quad(v(t1, R + 0.42, h), v(t0, R + 0.42, h), v(t0, R + 0.42, 0), v(t1, R + 0.42, 0), [Math.cos(m), 0, -Math.sin(m)], [0.12, 0.105, 0.1]);
  }
  const mk = (off: number) => {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx.slice());
    const m = new THREE.ShaderMaterial({ vertexShader: PAINT_V, fragmentShader: PAINT, uniforms: { ...env }, toneMapped: false, fog: false, side: THREE.DoubleSide, polygonOffset: off !== 0, polygonOffsetFactor: off, polygonOffsetUnits: off * 4 });
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; pos.length = nor.length = col.length = idx.length = 0; return o;
  };
  G.add(mk(0));
  // เส้นถนน
  const strip = (x: number, y: number, ux: number, uy: number, L: number, W: number, k: number[]) => { const nx = -uy * W, ny = ux * W, a = ux * L, b = uy * L, Y = 0.014; quad([x - a - nx, Y, -(y - b - ny)], [x + a - nx, Y, -(y + b - ny)], [x + a + nx, Y, -(y + b + ny)], [x - a + nx, Y, -(y - b + ny)], [0, 1, 0], k); };
  const clear = (x: number, y: number, me: (typeof ROADS)[number]) => !PLAZAS.some((p) => p.kind === 'stone' && Math.hypot(p.x - x, p.y - y) < p.r + 0.5) && !ROADS.some((r) => r !== me && r.kind !== 'path' && nearLine(r.pts, x, y).d < r.half + 1) && waterDist(x, y) > 1;
  for (const r of ROADS) {
    if (r.kind !== 'road') continue;
    for (let i = 0; i < r.pts.length - 1; i++) {
      const [x0, y0] = r.pts[i]!, [x1, y1] = r.pts[i + 1]!, L = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / L, uy = (y1 - y0) / L;
      for (let t = 3; t < L - 2; t += 6) { const x = x0 + ux * t, y = y0 + uy * t; if (clear(x, y, r)) strip(x, y, ux, uy, 1.5, 0.075, [0.42, 0.34, 0.12]); }
      for (const s of [-1, 1]) for (let t = 1; t < L - 1; t += 2) { const x = x0 + ux * t - uy * s * (r.half - 0.5), y = y0 + uy * t + ux * s * (r.half - 0.5); if (clear(x, y, r)) strip(x, y, ux, uy, 1.0, 0.05, [0.26, 0.26, 0.27]); }
      // ทางม้าลายก่อนถึงทางแยก
      for (const t of [6, L - 6]) { const x = x0 + ux * t, y = y0 + uy * t; if (L < 24 || !clear(x, y, r)) continue; for (let k = -r.half + 0.7; k < r.half - 0.4; k += 0.95) strip(x - uy * k, y + ux * k, ux, uy, 1.4, 0.26, [0.34, 0.33, 0.32]); }
    }
  }
  G.add(mk(-2));
  return G;
}

/** เงาสะท้อนยาวของดวงไฟบนพื้นเปียก: การ์ดจอคำนวณตำแหน่งสะท้อนเอง */
export class Streaks {
  readonly mesh: THREE.Mesh;
  private p: number[] = []; private c: number[] = [];
  private g = new THREE.InstancedBufferGeometry();
  constructor(kind: 'CITY' | 'DUEL' | 'CAVE', z: ZoneMaps | null, wet: number, y = 0.03) {
    this.g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); this.g.setIndex([0, 2, 1, 0, 3, 2]);
    const vert = /* glsl */ `attribute vec4 iL; attribute vec4 iC; uniform float uY; varying vec2 vP; varying vec3 vC; varying vec3 vW; varying float vZ; varying float vS;
      void main() { vec2 d = iL.xz - cameraPosition.xz; float D = length( d ); d /= max( D, 0.01 ); float cy = max( cameraPosition.y, 0.6 ), t = cy / ( cy + iL.y ); vec2 q = cameraPosition.xz + d * D * t;
        float ln = clamp( 0.085 * D * ( 1.0 + iL.y * 0.10 ) + 0.7, 0.7, 6.0 ), w = iL.w * ( 0.30 + 0.008 * D );
        float on = step( D, 75.0 ) * step( 2.0, D ); if ( iC.w > -9.0 ) on *= step( 0.0, dot( vec2( sin( iC.w ), cos( iC.w ) ), -d ) );
        vec3 p = vec3( q.x, uY, q.y ) + vec3( d.y, 0.0, -d.x ) * position.x * w * on + vec3( d.x, 0.0, d.y ) * position.z * ln * on;
        vP = position.xz; vC = iC.rgb * ( 1.0 - smoothstep( 40.0, 75.0, D ) ); vW = p; vS = fract( iL.x * 0.37 + iL.z * 0.11 ); vec4 mv = viewMatrix * vec4( p, 1.0 ); vZ = -mv.z; gl_Position = projectionMatrix * mv; }`;
    const frag = /* glsl */ `varying vec2 vP; varying vec3 vC; varying vec3 vW; varying float vZ; varying float vS;
${ENV_GLSL}
${WET}
void main() { float a = pow( max( 0.0, 1.0 - abs( vP.x ) ), 1.6 ) * pow( max( 0.0, 1.0 - vP.y * vP.y ), 1.5 );
  float br = n21( vec2( vP.y * 7.0 + vS * 40.0, uTime * 0.7 + vS * 9.0 ) ) * 0.6 + n21( vec2( vP.y * 17.0, vP.x * 1.5 + uTime ) ) * 0.4; a *= smoothstep( 0.30, 0.55, br );
  float w = wetAt( vW.xz ); vec3 c = vC * a * w * 0.85 * ( 1.0 - smoothstep( uFogR.x, uFogR.y, vZ ) ) * ( 1.0 - uTheatre );
  gl_FragColor = vec4( c, 1.0 ); }`;
    const m = mat(frag, { [kind]: '' }, z, wet, { uY: { value: y } }, vert);
    m.transparent = true; m.depthWrite = false; m.blending = THREE.AdditiveBlending; m.polygonOffset = true; m.polygonOffsetFactor = -3; m.polygonOffsetUnits = -12;
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 1;
  }
  add(x: number, h: number, z: number, color: string, w = 1, face = -10) { const c = tmp.set(color); this.p.push(x, h, z, w); this.c.push(c.r, c.g, c.b, face); }
  build() {
    this.g.setAttribute('iL', new THREE.InstancedBufferAttribute(new Float32Array(this.p), 4)); this.g.setAttribute('iC', new THREE.InstancedBufferAttribute(new Float32Array(this.c), 4));
    this.g.instanceCount = this.p.length / 4; this.mesh.visible = this.p.length > 0;
  }
}
const tmp = new THREE.Color();
